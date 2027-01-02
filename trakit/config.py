import json
import typing
from importlib.resources import files


class Config:
    def __init__(self, config: typing.Mapping[str, typing.Any] | None):
        config_file = files(__package__).joinpath('data/config.json')
        with config_file.open('rb') as f:
            cfg: dict[str, typing.Any] = json.load(f)
        if config:
            cfg.update(config)

        self.ignored: set[str] = {word.lower() for word in cfg.get('ignored', [])}
        self.ambiguous_codes: frozenset[str] = frozenset(cfg.get('ambiguous-codes', []))
        self.word_codes: set[str] = {code.upper() for code in cfg.get('word-codes', [])}
        self.bracket_tags: set[str] = set(cfg.get('bracket-tags', []))
        self.countries: typing.Mapping[str, str] = cfg.get('countries', {})
        self.country_languages: typing.Mapping[str, list[str]] = cfg.get('country-languages', {})
        self.languages: typing.Mapping[str, str] = cfg.get('languages', {})
        self.scripts: typing.Mapping[str, str] = cfg.get('scripts', {})
        self.regions: typing.Mapping[str, str] = cfg.get('regions', {})
        self.language_regions: typing.Mapping[str, typing.Mapping[str, str]] = cfg.get('language-regions', {})
        self.implicit_languages: typing.Mapping[str, str] = cfg.get('implicit-languages', {})
        self.implicit_countries: set[str] = {name.lower() for name in self.implicit_languages if len(name) == 2}
