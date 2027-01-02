import pytest
from rebulk import Rebulk

from trakit.codes import CodeReader
from trakit.config import Config
from trakit.words import to_words

from . import parameters_from_yaml


def find_codes(value: str) -> list[str]:
    flags = Rebulk().string('SDH', name='hearing_impaired').string('commentary', name='commentary', ignore_case=True)
    words = to_words(value)
    reader = CodeReader(Config(None), value, words, flags.matches, None)
    return [word.value for i, word in enumerate(words) if reader.is_code(i)]


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__))
def test_is_code(value: str, expected: list[str]) -> None:
    # given

    # when
    actual = find_codes(value)

    # then
    assert actual == expected


@pytest.mark.parametrize('code', sorted(Config(None).word_codes))
def test_word_code_next_to_a_word(code: str) -> None:
    # given

    # when
    actual = find_codes(f'{code} AUDIO')

    # then
    assert actual == []
