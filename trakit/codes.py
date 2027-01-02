"""The ISO 639-1 and ISO 639-2 codes, and the question: is this word of a title a code or a normal word?"""

import re
import typing
from functools import cached_property
from itertools import pairwise

from babelfish import LANGUAGE_MATRIX, Language
from rebulk.match import Match

from trakit.config import Config
from trakit.words import Word


def _read_codes(rows: typing.Iterable[typing.Any]) -> dict[str, Language]:
    return {code: Language(row.alpha3) for row in rows for code in (row.alpha2, row.alpha3, row.alpha3b) if code}


# sdh and dts are only in ISO 639-3, and und and mul are not languages
_rows = [row for row in LANGUAGE_MATRIX if row.alpha3b and row.scope != 'S']
CODES = _read_codes(_rows)
# The code of a language with no 2-letter code is usually a word: NEW, WAR
COMMON_CODES = _read_codes(row for row in _rows if row.alpha2)

# These join two words: EN/FR, EN & FR, HE-AAC, and DR. NO
joiner_re = re.compile(r' *[,/&+] *|[-_]|[.] *')


class CodeReader:
    """Decide which words of one title are codes."""

    def __init__(
        self,
        config: Config,
        value: str,
        words: list[Word],
        find_flags: typing.Callable[[str], typing.Iterable[Match]],
        expected: Language | None,
    ):
        self.word_codes = config.word_codes
        # the code of the expected language is not ambiguous
        self.ambiguous = {
            code
            for code in config.ambiguous_codes
            if expected is None or CODES.get(code.lower()) != Language(expected.alpha3)
        }
        self.country_codes = config.implicit_countries
        self.value = value
        self.words = words
        self.find_flags = find_flags
        # the text before each word, and after the last word
        self.gaps = [
            value[: words[0].start],
            *(value[a.end : b.start] for a, b in pairwise(words)),
            value[words[-1].end :],
        ]

    def is_code(self, i: int) -> bool:
        value = self.words[i].value
        if value in self.ambiguous:
            return False
        if len(self.words) == 1:
            return value.lower() in CODES or self._is_known(value)

        clear = self.is_clear(value)
        # En, No, and Ron are words or names
        if not self._is_known(value) or value.istitle() and not clear:
            return False

        left, right = self.is_open(i, 0), self.is_open(i, 1)
        if left and right or self.in_brackets(i, i + 1) or self._has_only_codes(value):
            return True

        # next to a normal word, only a clear code counts. The end of a compound does not: DTS-ES
        if not clear or self.gaps[i] == '-' and not left:
            return False
        # EN is a word in VOZ EN OFF, and a code in Full EN SRT
        in_upper_case = all(w.value.isupper() for w in self.words[i - 1 : i + 2])
        return left or right or value.isupper() and not in_upper_case

    def is_clear(self, value: str) -> bool:
        """Is this code clear? EN, eng, and Ger are. NO is also a word, and en and En can be a word."""
        return (value.isupper() or len(value) == 3) and value.upper() not in self.word_codes

    def in_brackets(self, start: int, end: int) -> bool:
        before, after = self.gaps[start].rstrip(), self.gaps[end].lstrip()
        return before[-1:] in tuple('([\uff08') and after[:1] in tuple(')]\uff09')

    def is_isolated(self, i: int, side: int) -> bool:
        """The title ends on this side (0 is left, 1 is right), or a separator is there."""
        gap = self.gaps[i + side]
        return i + side in (0, len(self.words)) or bool(gap.strip()) and not joiner_re.fullmatch(gap)

    def is_apart(self, i: int, side: int) -> bool:
        """The title ends on this side, or a separator, a comma, or a flag is there."""
        return self.is_isolated(i, side) or self.gaps[i + side].strip() == ',' or i + 2 * side - 1 in self._flags

    def _is_known(self, value: str) -> bool:
        return value.lower() in COMMON_CODES or value.lower() in self.country_codes

    def is_open(self, i: int, side: int) -> bool:
        """No normal word is directly on this side: a separator, a flag, or a word with a digit."""
        if i + side in (0, len(self.words)):
            return True

        neighbor = i + 2 * side - 1
        other = self.words[neighbor].value
        # a number can belong to a word: IT 2, IT (2017), and No. 1
        if other.isnumeric():
            return not side and bool(self.gaps[i].strip())
        return self.is_isolated(i, side) or _has_digit(other) or self._is_flag(neighbor, self.words[i].value)

    def _has_only_codes(self, value: str) -> bool:
        """The title has only codes, flags, and words with a digit, and one code is not a word: en/fr, NO/DA SDH."""
        others = [w.value for i, w in enumerate(self.words) if not _has_digit(w.value) and not self._is_flag(i, value)]
        return all(map(self._is_known, others)) and any(map(self._is_not_a_word, others))

    def _is_not_a_word(self, value: str) -> bool:
        return value.lower() in COMMON_CODES and value.upper() not in self.word_codes

    def _is_flag(self, i: int, code: str) -> bool:
        # commentary is a normal word next to a word: MY COMMENTARY
        return i in self._flags and (self._flags[i] != 'commentary' or self._is_not_a_word(code))

    @cached_property
    def _flags(self) -> dict[int, str | None]:
        flags = [(*m.span, m.name) for m in self.find_flags(self.value)]
        return {i: name for i, w in enumerate(self.words) for start, end, name in flags if start <= w.start < end}


def _has_digit(value: str) -> bool:
    return any(c.isdigit() for c in value)
