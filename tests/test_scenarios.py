import typing

import pytest

from trakit import trakit

from . import parameters_from_yaml, to_text


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__))
def test_scenarios(value: str, expected: typing.Mapping[str, typing.Any]) -> None:
    # given

    # when
    actual = trakit(value)

    # then
    assert to_text(actual) == expected
