import re
import typing

from babelfish import COUNTRIES, LANGUAGE_MATRIX, SCRIPTS, Country, Language, LanguageReverseError, Script
from rebulk import Rebulk

from trakit.codes import CODES, CodeReader
from trakit.config import Config
from trakit.context import Context
from trakit.region import with_region
from trakit.words import (
    blank_base_name_and_extension,
    blank_negated_words,
    blank_release_names,
    to_groups,
    to_words,
)

filename_word_re = re.compile(r'[^ .]+')


class Candidate(typing.NamedTuple):
    """The words that show a language (first index and end index), and the language."""

    start: int
    end: int
    lang: Language


class Names:
    """The names of the languages and countries, in lower case."""

    def __init__(self, config: Config):
        self.config = config
        self.regions = {name.lower(): region for name, region in config.regions.items()}
        self.scripts = {name.lower(): Script(code) for name, code in config.scripts.items()}

        # words that imply a language: VFF is fr-FR, US is en-US, and Latin is es-419
        self.implied = {name.lower(): _from_config(code) for name, code in config.implicit_languages.items()}
        self.implied_regions = {name: self.implied[code] for name, code in self.regions.items() if code in self.implied}

        # the name of a rare language can be a word, so it counts only alone: Kim, Toro. Standard Estonian is clear
        self.rare = {
            row.name.lower(): Language(row.alpha3) for row in LANGUAGE_MATRIX if not row.alpha3b and ' ' not in row.name
        }
        languages = {
            row.name.lower(): Language(row.alpha3) for row in LANGUAGE_MATRIX if row.name.lower() not in self.rare
        }
        languages |= {name.lower(): _from_config(code) for name, code in config.languages.items()}
        # the code of another language is not a name: ga is Irish, and Ga is also a language of Ghana
        self.languages = {name: lang for name, lang in languages.items() if CODES.get(name, lang) == lang}

        countries = {name.lower(): Country(code) for code, name in COUNTRIES.items()}
        countries |= {code.lower(): Country(code) for code in COUNTRIES}
        countries |= {name.lower(): Country(code) for name, code in config.countries.items()}
        self.countries = {name: country for name, country in countries.items() if name not in self.languages}

        # the name of a country implies the same language as its code: American is en-US
        for name, country in self.countries.items():
            if country.alpha2.lower() in self.implied:
                self.implied.setdefault(name, self.implied[country.alpha2.lower()])

        self.max_words = 1 + max(name.count(' ') for name in (*self.languages, *self.countries, *self.implied))

    def is_official(self, lang: Language, country: Country) -> bool:
        return lang.alpha3 in self.config.country_languages.get(country.alpha2, [])


class TitleReader:
    """Find the languages of one title. The first language that the caller accepts is the best one."""

    def __init__(self, names: Names, codes: CodeReader, expected: Language | None):
        self.names = names
        self.config = names.config
        self.codes = codes
        self.words = codes.words
        self.expected = expected
        self.tags = list(self._find_tags())
        # the words of a tag, a country, or a region: CA in EN (CA) is not a second language
        # _complete adds words while find_languages runs, also when the caller rejects the language
        self.used = {i for tag in self.tags for i in range(tag.start, tag.end)}
        self.groups = [g for g in to_groups(self.words, names.max_words) if g[2].lower() not in self.config.ignored]
        self.by_name = list(self._find_names())
        self.by_code = list(self._find_codes())
        self.languages = [
            found
            for found in (*self.tags, *self.by_name, *self.by_code)
            if self.words[found.start].value not in self.config.ambiguous_codes
        ]
        # a region wins over the other words that imply a language: US Latin is es-419
        self.by_region = list(self._find_implied(names.implied_regions))
        self.by_word = [*self.by_region, *self._find_implied(names.implied)]

    def find_languages(self) -> typing.Iterator[Candidate]:
        yield from self.tags
        for found in (*self.by_name, *self.by_code, *self.by_word):
            if self._is_free(found.start, found.end):
                yield from self._complete(found)

        title = ' '.join(w.value for w in self.words).lower()
        if title in self.names.rare and title not in self.config.ignored:
            yield Candidate(0, len(self.words), self.names.rare[title])

    def _is_free(self, start: int, end: int) -> bool:
        return self.used.isdisjoint(range(start, end))

    def _find_tags(self) -> typing.Iterator[Candidate]:
        end = 0
        for start in range(len(self.words) - 1):
            # the longest tag wins: zh-Hans-CN, then zh-Hans
            for size in (3, 2):
                lang = self._read_tag(start, start + size) if end <= start <= len(self.words) - size else None
                if lang:
                    end = start + size
                    yield Candidate(start, end, lang)

    def _read_tag(self, start: int, end: int) -> Language | None:
        code, *subtags = [w.value for w in self.words[start:end]]
        lang = CODES.get(code.lower())
        if lang is None or any(gap not in ('-', '_') for gap in self.codes.gaps[start + 1 : end]):
            return None

        # en-FR is a tag, but EN-FR is two languages
        standard = code.islower() and all(len(s) != 2 or s.isupper() for s in subtags)
        # no-no can be two words
        clear = code.upper() not in self.config.word_codes
        alone = len(self.words) == end - start or self.codes.in_brackets(start, end)
        if code.isupper():
            alone = alone or self.codes.is_open(start, 0) and self.codes.is_open(end - 1, 1)
        if not (standard or clear or alone):
            return None

        for subtag in subtags:
            country = self._get_country(subtag) if len(subtag) == 2 else None
            region = self.config.language_regions.get(lang.alpha3, {}).get(subtag.upper(), subtag)
            if region in self.names.regions.values():
                lang = with_region(lang, region)
            # Thai is the language, not the script
            elif subtag.capitalize() in SCRIPTS and subtag.lower() not in self.names.languages:
                lang = Language(lang.alpha3, country=lang.country, script=Script(subtag.capitalize()))
            elif country and (standard or self.names.is_official(lang, country)):
                lang = Language(lang.alpha3, country=country, script=lang.script)
            else:
                return None

        return lang

    def _find_names(self) -> typing.Iterator[Candidate]:
        for start, end, text in self.groups:
            name = text.lower()
            # Latin is usually the region, not the language of Rome
            is_implied = name in self.names.implied or name in self.names.implied_regions
            lang = self.names.languages.get(name)
            if lang is not None and (not is_implied or self._is_expected(lang)):
                yield Candidate(start, end, lang)

    def _find_codes(self) -> typing.Iterator[Candidate]:
        for i, word in enumerate(self.words):
            lang = CODES.get(word.value.lower())
            if lang is None or not self._is_free(i, i + 1):
                continue

            found = Candidate(i, i + 1, lang)
            is_language = self._is_language_code(word.value) or self._is_expected(lang)
            if is_language and self.codes.is_code(i) or self._has_country_in_brackets(found):
                yield found

    def _is_expected(self, lang: Language) -> bool:
        return self.expected is not None and self.expected.alpha3 == lang.alpha3

    def _is_language_code(self, text: str) -> bool:
        # CA is usually Canada, not Catalan
        lang = CODES.get(text.lower())
        return lang is not None and self.names.implied.get(text.lower(), lang).alpha3 == lang.alpha3

    def _has_country_in_brackets(self, found: Candidate) -> bool:
        # HI is usually a flag, but HI (IN) is Hindi. No (Norway) is a word
        code = self.words[found.start].value
        if code.istitle() and code.upper() in self.config.word_codes:
            return False
        if found.end == len(self.words) or not self.codes.in_brackets(found.end, found.end + 1):
            return False
        country = self._read_country(found, found.end, found.end + 1, self.words[found.end].value)
        return country is not None and self.names.is_official(found.lang, country)

    def _find_implied(self, names: dict[str, Language]) -> typing.Iterator[Candidate]:
        for start, end, text in self.groups:
            lang = names.get(text.lower())
            # FR is the country, but fr is the language
            if lang is None or len(text) == 2 and text.islower() and CODES.get(text) == Language(lang.alpha3):
                continue
            if text.lower() not in self.config.implicit_countries or self.codes.is_code(start):
                yield Candidate(start, end, lang)

    def _complete(self, found: Candidate) -> typing.Iterator[Candidate]:
        """Yield the language with the country, the region, or the script of the other words, then alone."""
        lang = found.lang
        if lang != Language(lang.alpha3):
            self.used.update(range(found.start, found.end))
            yield found
            return

        others = [g for g in self.groups if self._belongs_to(found, g[0], g[1])]
        regions = self.config.language_regions.get(lang.alpha3, {})
        yield from self._find_precise(found, self.by_region)
        for start, end, text in others:
            country = self._read_country(found, start, end, text)
            if text in regions:
                self.used.update(range(start, end))
                yield _extend(found, start, end, with_region(lang, regions[text]))
            elif country:
                self.used.update(range(start, end))
                yield _extend(found, start, end, Language(lang.alpha3, country=country))

        for start, end, text in others:
            script = self._read_script(found, start, end, text)
            if script:
                yield _extend(found, start, end, Language(lang.alpha3, script=script))

        yield from self._find_precise(found, self.by_word)
        yield found

    def _find_precise(self, found: Candidate, implied: list[Candidate]) -> typing.Iterator[Candidate]:
        # a more precise word for the same language: Français VFQ is fr-CA. In FR VFQ, the country of FR comes last
        # the word can be a part of the name: Bahasa Indonesia
        for other in sorted(implied, key=lambda o: o.start == found.start):
            start, end, lang = other
            is_same = lang.alpha3 == found.lang.alpha3 and lang != found.lang
            is_inside = found.start <= start and end <= found.end
            if is_same and (is_inside or self._belongs_to(found, start, end)):
                self.used.update(range(start, end))
                yield _extend(found, start, end, lang)

    def _belongs_to(self, found: Candidate, start: int, end: int) -> bool:
        """The language before these words is their owner. With no language before them, it is the one after them."""
        if not (end <= found.start or start >= found.end) or not self._is_free(start, end):
            return False
        # American in Latin American is not the country
        if any(region.start < start < region.end for region in self.by_region):
            return False

        others = [o for o in self.languages if o.end <= found.start or o.start >= found.end]
        owner = max((o for o in (found, *others) if o.end <= start), key=lambda o: o.start, default=None)
        following = min((o for o in (found, *others) if o.start >= end), key=lambda o: o.start, default=None)
        # English / Canadian French, but in FR CA EN the country comes after its language
        is_adjacent = following and following.start == end and self.codes.gaps[end].isspace()
        if owner is None or is_adjacent and len(self.words[start].value) > 2:
            owner = following
        return owner is not None and owner.lang.alpha3 == found.lang.alpha3

    def _get_country(self, text: str) -> Country | None:
        return None if text.lower() in self.config.ignored else self.names.countries.get(text.lower())

    def _read_country(self, found: Candidate, start: int, end: int, text: str) -> Country | None:
        """Return the country that these words add to the language."""
        country = self._get_country(text)
        if country is None:
            return None

        codes = self.codes
        after = start == found.end and not codes.gaps[start].strip(' ([-_.')
        before = end == found.start and not codes.gaps[end].strip(' -_.')
        official = self.names.is_official(found.lang, country)
        if len(text) > 2 or not text.isascii():
            # the name of a country with another language can be a name of a person: John France (English)
            alone = codes.is_isolated(start, 0) and codes.is_isolated(end - 1, 1)
            return country if official or before or after or alone else None

        # a release tag in square brackets is not a country: English [NF]
        if not official or text in self.config.bracket_tags and codes.gaps[start].endswith('['):
            return None
        if not text.isupper():
            # a country in French (ca), but not in Français (fr) and French [iT]
            is_country = codes.in_brackets(start, end) and CODES.get(text.lower()) != found.lang
            return country if is_country and text in (text.lower(), text.title()) else None
        if self._is_listed(found, start, text):
            return None
        if before:
            # GB English, but not IN ENGLISH
            return country if start == 0 and not self.words[found.start].value.isupper() else None
        return country if after or codes.is_apart(start, 0) and codes.is_apart(start, 1) else None

    def _is_listed(self, found: Candidate, start: int, text: str) -> bool:
        # SV - FI and Swedish, FI are two languages, but Swedish - FI is one language with its country
        is_code = self.words[found.start].value.lower() in CODES
        in_list = ',' in self.codes.gaps[start] or is_code and self.codes.is_isolated(start, 0)
        # CH is usually Switzerland, not Chamorro
        is_language = self._is_language_code(text) and text not in self.config.ambiguous_codes
        return (
            in_list
            and is_language
            and CODES[text.lower()] != found.lang
            and not self.codes.in_brackets(start, start + 1)
        )

    def _read_script(self, found: Candidate, start: int, end: int, text: str) -> Script | None:
        if text.lower() in self.names.scripts:
            return self.names.scripts[text.lower()]
        # the code of a script can be a word: A Winter's Tale (English)
        alone = self.codes.is_open(start, 0) and self.codes.is_open(end - 1, 1)
        is_script = text in SCRIPTS and text.isalpha() and text.lower() not in self.names.languages
        return Script(text) if is_script and (alone or start == found.end) else None


def _extend(found: Candidate, start: int, end: int, lang: Language) -> Candidate:
    # a flag after the country is next to the language: English (US) Signs
    return Candidate(found.start, end if start == found.end else found.end, lang)


class LanguageFinder:
    def __init__(self, config: Config, flags: Rebulk):
        self.names = Names(config)
        self.flags = flags

    def find(self, value: str, context: Context) -> tuple[int, int, dict[str, typing.Any]] | None:
        find = self._find_in_filename if context.type == 'filename' else self._find_in_title
        return next(
            ((start, end, {'value': lang}) for start, end, lang in find(value, context) if context.accept(lang)), None
        )

    def _find_in_title(self, value: str, context: Context) -> typing.Iterator[tuple[int, int, Language]]:
        value = blank_negated_words(blank_release_names(value))
        words = to_words(value)
        if words:
            expected = context.expected_language
            codes = CodeReader(self.names.config, value, words, self.flags.matches, expected)
            for start, end, lang in TitleReader(self.names, codes, expected).find_languages():
                yield words[start].start, words[end - 1].end, lang

    def _find_in_filename(self, value: str, context: Context) -> typing.Iterator[tuple[int, int, Language]]:
        # as Jellyfin, then subliminal: the last code before the extension, read from right to left
        words = to_words(blank_base_name_and_extension(value), filename_word_re)[::-1]
        # hi is Hindi only when no other language comes before it
        for word in sorted(words, key=lambda w: w.value.lower() == 'hi'):
            lang = _from_tag(word.value.lower().replace('_', '-'))
            if lang is not None:
                yield word.start, word.end, lang


def _from_config(code: str) -> Language:
    lang: Language = Language(code) if len(code) == 3 else Language.fromietf(code)
    return lang


def _from_tag(tag: str) -> Language | None:
    if tag in CODES:
        return CODES[tag]

    try:
        lang: Language = Language.fromietf(tag)
    except (ValueError, LanguageReverseError):
        return None

    # babelfish 0.7 also reads old codes: in for Indonesian
    return lang if tag.split('-')[0] in CODES or lang.scope == 'special' else None


def language(config: Config, flags: Rebulk) -> Rebulk:
    return Rebulk().functional(LanguageFinder(config, flags).find, name='language')
