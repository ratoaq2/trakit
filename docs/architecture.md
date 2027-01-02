# Architecture

trakit is a library and a CLI. It guesses metadata from a track title or a file name: language, SDH,
forced, closed caption, commentary, descriptive, and alternate version. It uses
[rebulk](https://github.com/guessit-io/rebulk) for the rule-based matching and
[babelfish](https://github.com/Diaoul/babelfish) for the language and country codes. It comes from the
same family as [GuessIt](https://github.com/guessit-io/guessit) and [KnowIt](https://github.com/ratoaq2/knowit).
`docs/usage.md` has the user view: the CLI options, the output keys, and the Python API.

## Modules

| Module | Role |
| --- | --- |
| `trakit/api.py` | `TrakItApi`, the module-level `trakit()`, and `default_api`. The public entry point. |
| `trakit/__main__.py` | The CLI (argparse) with JSON and YAML output. The `trakit` entry point in `[project.scripts]`. |
| `trakit/config.py` | Loads `trakit/data/config.json`, and replaces its keys with the `TrakItApi(config)` mapping. |
| `trakit/context.py` | `Context` for one call: the expected language and the input type (track name or file name). |
| `trakit/patterns.py` | Configures the rebulk matcher: the rules and the patterns. See `docs/matching.md`. |
| `trakit/words.py` | Splits a title into words and groups of words, and blanks the words that are never a language. |
| `trakit/codes.py` | The ISO 639 codes, and `CodeReader`: is this word of a title a code or a normal word? |
| `trakit/language.py` | The language rules: `Names` (from the config and babelfish), `TitleReader`, and `LanguageFinder`. |
| `trakit/region.py` | Reads and sets the region of a language. babelfish before 0.7 has no regions. |
| `trakit/data/config.json` | Generated data. See `docs/matching.md`, "Generated data". |
