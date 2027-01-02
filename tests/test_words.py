import typing

import pytest

from trakit.words import blank_negated_words, blank_release_names, to_groups, to_words

from . import parameters_from_yaml


class WordFixture(typing.TypedDict):
    start: int
    end: int
    value: str


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__, 'to_words'))
def test_to_words(value: str, expected: list[WordFixture]) -> None:
    # given

    # when
    actual = to_words(value)

    # then
    assert [w._asdict() for w in actual] == expected


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__, 'to_groups'))
def test_to_groups(value: str, expected: list[list[int | str]]) -> None:
    # given
    words = to_words(value)

    # when
    actual = to_groups(words, 3)

    # then
    assert list(actual) == [tuple(group) for group in expected]


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__, 'blank_release_names'))
def test_blank_release_names(value: str, expected: str) -> None:
    # given

    # when
    actual = blank_release_names(value)

    # then
    assert actual == expected


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__, 'blank_negated_words'))
def test_blank_negated_words(value: str, expected: str) -> None:
    # given

    # when
    actual = blank_negated_words(value)

    # then
    assert actual == expected
