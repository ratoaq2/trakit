import re
import typing
from pathlib import Path

seps = frozenset(r' [](){}+*|=-_~#/\\.,;:' + '\uff08\uff09')
_sep = re.escape(''.join(seps))
# 5.1 is one word
word_re = re.compile(rf'(?:[^{_sep}]|(?<=\d)\.(?=\d))+')
release_name_re = re.compile(r'[^\.\s]+(?:\.[^\.\s]+){2,}')
# Non-English is not English, and Non-US is not the country US. Hi-Fi is not Hindi, and HE-AACv2 is not Hebrew
negated_word_re = re.compile(
    rf'(?<![^{_sep}])(?:non[{_sep}]+[^{_sep}]+|(?:hi|lo)-fi(?![^{_sep}])|he[{_sep}]aac)', re.IGNORECASE
)


class Word(typing.NamedTuple):
    start: int
    end: int
    value: str


def to_words(value: str, pattern: re.Pattern[str] = word_re) -> list[Word]:
    """Split on the separators. A word has a letter or a digit, and its value has no apostrophes."""
    return [
        Word(m.start(), m.end(), m.group().replace("'", ''))
        for m in pattern.finditer(value)
        if any(c.isalnum() for c in m.group())
    ]


def to_groups(words: list[Word], max_items: int) -> typing.Iterator[tuple[int, int, str]]:
    """Yield the first index, the end index, and the text of each group of words, the largest groups first."""
    for size in range(min(max_items, len(words)), 0, -1):
        for i in range(len(words) - size + 1):
            yield i, i + size, ' '.join(w.value for w in words[i : i + size])


def blank(string: str, start: int, end: int) -> str:
    return string[:start] + ' ' * (end - start) + string[end:]


def blank_release_names(value: str) -> str:
    return release_name_re.sub(lambda m: ' ' * len(m.group()), value)


def blank_negated_words(value: str) -> str:
    return negated_word_re.sub(lambda m: ' ' * len(m.group()), value)


def blank_base_name_and_extension(value: str) -> str:
    p = Path(value)
    start = len(value) - len(p.name) + len(p.stem.split('.')[0])
    end = len(value) - len(p.suffix)

    return blank(blank(value, 0, start), end, len(value))
