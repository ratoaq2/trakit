# Matching rules

trakit is a rule-based matcher, not a general parser. The rules are in `trakit/patterns.py`,
`trakit/codes.py`, `trakit/language.py`, `trakit/words.py`, and `trakit/context.py`.

## Change a rule

- Add a case to `tests/test_scenarios.yml` for each new behavior. The format is `input: {expected guess}`,
  or `input: {}` when trakit must find nothing. This file is the main regression suite for the matching.
- Add negative cases too. A new word changes the result for each trakit user. Show that the current
  results do not change.

## Flags

The flag patterns are in the `others` Rebulk in `trakit/patterns.py`. Each match must have a separator on
both sides (`seps` in `trakit/words.py`). A pattern can contain a character that is not in `seps`, for
example `&`.

- A short code that is also a language or country code (`HI`, `AD`) has the tag `after-language`. The
  rule `RemoveCodeWithoutLanguage` removes it when no language comes before it.
- A common word that is a flag only in some positions (`signs`, `foreign`) has the tag
  `start-or-next-to-language`. The rule `RemoveWordNotAtStartOrNextToLanguage` keeps it only at the start
  of the title, or when only separators come between the language and the word. `Styled Signs` and
  `English (Signs)` give `forced`. `Full Subtitles Signs` does not.
- A flag code that is also a country code (`cc`, `ad`) must be in `ignored_words`. See "Blocked words".

## The language of a track name

`TitleReader` in `trakit/language.py` collects the words that show a language. It sorts them by the type of
evidence. The first one that agrees with the expected language is the result.

| Step | Evidence | Example |
| --- | --- | --- |
| 1 | A language tag | `en-CA SDH` gives `en-CA` |
| 2 | A language name | `en - Français` gives `fr` |
| 3 | A code | `EN AC3 5.1` gives `en` |
| 4 | A word or a country that implies a language (`implicit-languages`) | `VFQ` gives `fr-CA`, `US` gives `en-US` |
| 5 | The name of a rare language, only when it is the full title | `Venetian` gives `vec` |

In each step, the first one from the left wins. `EN/FR` and `EN, DE, FR` give `en`. For names, the longest name in
the title wins, then the first one: `Norwegian Bokmål` gives `nb`. In step 4, a region wins over the other words:
`US Latin` gives `es-419`.

`Latin` is usually the region, so it gives `es-419`. Only with the expected language `la`, it is the language Latin.

A rare language has no ISO 639-2 code. Its name is often a word or the name of a person (`Kim`, `Toro`, `The`). A name
with more than one word is clear, so `Standard Estonian (SDH)` gives `ekk`. The code of a different language is not a
name: `Ron` is Romanian, not the language Ron of Nigeria.

There is no list of formats or labels. A new format changes nothing, because trakit looks only at the codes.

## Is this word a code?

`CodeReader.is_code` in `trakit/codes.py` decides it. Only ISO 639-1 and ISO 639-2 codes count, so `sdh` and `dts`
are not codes. The country codes in `implicit-languages` (`US`, `BR`) use the same rules. These are the rules, in order:

1. **The code is the full title.** It counts in any case: `de`, `GER`, `Ron`, `[ger]`. `ca`, `br`, and `uk` are the
   country, and with an expected language they can be the language.
2. **The code stands alone in a longer title.** It counts: `IT AC3 5.1`, `Audio: IT`, `Subtitles (no)`, `NO SDH`. A code
   stands alone when it is in brackets, or when each side has one of these:
   - the start or the end of the title
   - a separator. `/`, `,`, `&`, `+`, `.`, `_`, and a hyphen with no spaces join two words, so they do not separate.
     `DR. NO` has no code
   - a flag (`SDH`)
   - a word with a digit (`AC3`, `5.1`). A whole number can be a part of a name, so it does not count.
     `IT 2`, `2 IT`, and `IT - 2017` give nothing. A number with a separator or a dot before the code counts:
     `1. IT`
3. **The title has only codes**, flags, and words with a digit, and one of the codes is not in `word-codes`. All the codes
   count: `en/fr`, `NO/DA SDH`.
4. **The code is next to a normal word.** Only a clear code counts: `EN AUDIO`, `Lektor PL`, `eng subs`. A clear code is
   in upper case or has 3 letters, and it is not in `word-codes`. So `NO AUDIO` and `en vivo` have no code. A clear code
   does not count in these places:
   - between two words in upper case: `VOZ EN OFF`
   - after a hyphen and a normal word: `DTS-ES`
   - not in upper case, when neither side has one of the things in rule 2: `the eng subs`. `Audio eng 5.1` gives `en`

In a longer title, these words are not a code. An official country in brackets is the only exception, see "Countries,
regions, and scripts".

- A capitalized code with 2 letters or from `word-codes`: `No SDH`, `Ben Commentary`. `Ger SDH` gives `de`.
- The code of a language with no 2-letter code: `NEW SDH`.

`commentary` is a flag, and also a normal word. For the codes in `word-codes` it is a normal word. So `MY COMMENTARY`
has no language, and `EN COMMENTARY` gives `en`.

Two lists have exceptions. The codes of ISO 639 limit the size of both lists:

- `word-codes` has the codes that are also a word, a name, or a short form in many titles: `NO`, `IT`, `MY`, `BEN`. The
  case does not matter.
- `ambiguous-codes` has the codes that usually have a different meaning in this case. They never count, also when they
  are the full title, but see `HI (IN)` in the next sections. `KR` and `CH` are usually a country, `HI` is a flag,
  `SD` is a format, `VO` is "version originale", `ch` is the channels (`5.1 ch`), and `eu` can be Europe. But `kr` is
  Kanuri, and `hi` is Hindi. A code counts when it is the code of the expected language.

Known limits:

- A title fully in upper case shows less. `EL CAMINO` gives `el`, because it has the same form as `EN AUDIO`.
- The codes in `word-codes` need a clean title. `NO Stereo` gives nothing.
- A code between two normal words can be a word. `PGS ENG FULL` and `Sub Eng Full` give nothing, the same as
  `VOZ EN OFF`.
- After a language name, a country code that is not in upper case needs brackets. `Portuguese Br` gives
  `pt`, and `Portuguese (Br)` gives `pt-BR`.

## Language tags

A language tag is the language with its country, region, or script: `en-CA`, `en_US`, `es-419`, `zh-Hans`, and
`zh-Hans-CN`. The separator must be `-` or `_`. These are the rules:

- The standard form has the language in lower case and the country in upper case. It is always a tag, for each
  valid country. `en-CH` gives `en-CH`, also when English is not official in Switzerland.
- In another case, it is a tag only when the language is official in the country (`country-languages`). `EN-US`
  gives `en-US`, and `EN-FR` is a list of two languages.
- In a longer title, a code from `word-codes` has a stricter rule, because `no-no` can be words. If the tag is not in the
  standard form, it counts only in brackets. In upper case, it can also stand alone: `IT-IT SDH`. The other codes count
  in any case: `pt-br subs`, `Pt-Br Forced`.
- A word in `ignored` is never the country. `en-CC` gives `en` with `closed_caption`.
- A code in `language-regions` is a region, in any case. `es-LA` gives `es-419`.

A tag is one unit. With the expected language `fr`, `en-CA` gives nothing, not `fr-CA`.

## Countries, regions, and scripts

After a name, a code, or a word that implies a language, trakit adds the first of these that the other words show. The
rules are the same for `English (CA)`, `EN (CA) HI`, and `EN CA SDH`.

Each country, region, or script belongs to only one language: the language before it. So `English / French (Canada)` and
`FR (CA) / English` give `en`. With no language before it, it belongs to the language after it. A country name directly
before a language also belongs to that language: `English / Canadian French` gives `en`. A word inside a region name is
not a country: `English, Latin American` gives `en`.

1. A region name (`regions`): `Spanish (Latin American)` gives `es-419`.
2. A code in `language-regions` for this language, with the same case, or a country. `Spanish (LA)` gives `es-419`.
   `Español (la versión original)` gives `es`.
3. A script (`scripts`): `Chinese (Traditional)` gives `zh-Hant`. The code of a script must be directly after the
   language or stand alone, because it can be a word: `A Winter's Tale (English)` gives `en`.
4. A word that implies the same language with a country: `Français VFQ` gives `fr-CA`.

A country must agree with one of these rules:

- A country name counts when the language is official in the country (`Español de España`). If not, it must be next to the
  language or stand alone. `English (Japan)` gives `en-JP`, and `John France (English)` gives `en`.
- A 2-letter code counts only when the language is official there, and only in these places:
  - directly after the language: `French (MA)`
  - between separators, commas, flags, or title ends: `Spanish SDH MX`. `French DTS-HD MA 2.0` gives `fr`.
  - at the start of the title, directly before the language: `GB English`. `IN ENGLISH` gives `en`.
- In a list, the code of a different language is not a country. `SV - FI` and `Swedish, FI` give `sv`. The codes in
  `ambiguous-codes` are usually a country, so `French, CH` gives `fr-CH`.
- A lower-case or capitalized code counts only in brackets, and not when it is the code of the language. `French (ca)`
  gives `fr-CA`. `Français (fr)` gives `fr`.
- A code in `bracket-tags`, directly after `[`, is not a country. These are release tags, for example of streaming
  services. `English [NF]` gives `en`.

An official country in brackets shows that the word before it is a code. `CA` is usually Canada, and `HI` is usually a
flag, but `CA (ES)` gives `ca-ES`, and `HI (IN)` gives `hi-IN`. This does not apply to a capitalized code from
`word-codes`: `No (Norway)` gives nothing.

`FR` gives `fr-FR`, because `implicit-languages` has the country `FR`. `fr` gives `fr`.

A region does not win over a different language: `Serbian (Latin)` gives `sr`.

## Blocked words

Before it looks for a language in a track name, trakit blanks these words:

1. The release names (`blank_release_names` in `trakit/words.py`).
2. `Hi-Fi`, `HE-AAC`, and `Non` with the word after it (`negated_word_re` in `trakit/words.py`). `Non-English Parts` and
   `Non-US` give no language, and `Non-English Parts (English)` gives `en`.

A release name has 3 or more parts with `.` between them and no space: `Some.Film.2021.1080p`.

The words in `ignored` (`ignored_words` in `tests/generator.json`) are never the name of a language or a country.
These are common words (`The Film`), names of people (`Jordan Peele`), and flag codes. `English CC (US)` gives `en-US`
with `closed_caption`, and `Catalan AD` gives `ca` with `descriptive`. A word in this list can still be a code: `dan`
gives `da`.

## File names

For the input type `filename`, trakit reads the language as Jellyfin 12.4 does, and then as subliminal
does. Track names are more noisy, so they use the rules above. File names use only these rules:

1. Blank the base name (up to the first `.`) and the extension.
2. Split the rest on `.` and space. `pt-br` and `pt_BR` stay one word.
3. Read the words from right to left. The first word that is a language code is the language.
4. A language code is an IETF tag (`fr`, `pt-br`, `en-gb`, `zh-hans`, `es-419`, and `pt_BR` with `_` as
   `-`) or an ISO 639-2 code (`fre` or `fra`). The language must have an ISO 639-2 code. So `sdh`, `and`, and
   `dts` (ISO 639-3 codes) are not a language. Old codes, such as `in` (Indonesian) and `iw` (Hebrew), are
   not a language. `Lost.in.Translation.srt` gives no language. `und`, `mul`, `mis`, and `zxx` count.
5. `hi` is Hindi only when no other language code comes before it. `movie.en.hi.srt` gives `en` with
   `hearing_impaired`.

A file name has no implicit languages, no country code alone, no language names, and no ignored
words. `movie.us.srt` and `movie.french.srt` give no language. `movie.uk.srt` gives `uk` (Ukrainian), but
the track name `uk` gives `en-GB`. `movie.pt.br.srt` gives `br`, because the last code wins. The flags
use the same patterns as track names.

## Generated data

`trakit/data/config.json` holds the data for the language rules: the country and language synonyms, the
official languages of each country, the scripts, the regions, the language-specific regions, the
bracket tags, the ambiguous codes, the word codes, and the ignored words. It is generated data. Never edit it by hand.

To change it:

1. Update `tests/generator.json`, or the sources that it reads. babelfish 0.7 has new names for some countries and
   languages, so the old names (`Turkey`, `Nyanja`) are in the `additional` lists. The sources are:
   [mledoze/countries](https://github.com/mledoze/countries),
   [mozilla/language-mapping-list](https://github.com/mozilla/language-mapping-list), and the CLDR
   [territoryInfo.json](https://github.com/unicode-org/cldr-json) (only the languages with an
   `_officialStatus`).
2. Run `uv run pytest -q tests/test_generate.py`. It downloads the sources (network access is necessary)
   and writes tests/generated/config.json (gitignored).
3. Copy that file over `trakit/data/config.json`.
4. Commit. The pre-commit hooks add the final newline, fix the line endings, and stop the commit. Stage
   the file again and commit again.

`test_generate_config` in `tests/test_generate.py` fails when the two files are different.

Add an entry to `language-regions`, `bracket-tags`, `ambiguous-codes`, or `word-codes` only when real data shows
the case. `bracket-tags` is a list of exceptions, not a list of all release tags. Most release tags have more
than 2 letters (`AMZN`, `DSNP`), so they are never a country code.
