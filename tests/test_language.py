import pytest

from trakit import TrakItApi
from trakit.language import LanguageFinder


def test_country_search_does_not_repeat_smaller_combinations(monkeypatch: pytest.MonkeyPatch) -> None:
    # given
    sentences: list[str] = []
    find_country = LanguageFinder._find_country

    def spy(self: LanguageFinder, value: str) -> object:
        sentences.append(value)
        return find_country(self, value)

    monkeypatch.setattr(LanguageFinder, '_find_country', spy)

    # when
    TrakItApi().trakit('English one two three four five six seven eight')

    # then
    # 3 combinations of 6 words, then the 8 single words
    assert [len(s.split()) for s in sentences] == [6] * 3 + [1] * 8
