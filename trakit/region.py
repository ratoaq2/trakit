from babelfish import SCRIPTS, Language, Script

try:
    from babelfish import Region  # type: ignore[attr-defined,unused-ignore]
except ImportError:
    # babelfish < 0.7 has no regions: a numeric script is a region
    Region = None  # type: ignore[assignment,misc,unused-ignore]
    SCRIPTS['419'] = 'Latin America and the Caribbean'


def get_region(lang: Language) -> str | None:
    region = lang.script if Region is None else lang.region
    return region.code if region and region.code.isnumeric() else None


def with_region(lang: Language, region: str) -> Language:
    if Region is None:
        return Language(lang.alpha3, country=lang.country, script=Script(region))
    # a language has a country or a region, not both
    return lang if lang.country else Language(lang.alpha3, region=region)
