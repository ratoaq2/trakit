import typing

import pytest

from tests import parameters_from_yaml, to_text
from trakit import api


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__, 'default_api'))
def test_default_api(value: str, expected: typing.Mapping[str, typing.Any]) -> None:
    # when
    actual = api.trakit(value)

    # then
    assert to_text(actual) == expected


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__, 'options'))
def test_options(value: str, expected: dict[str, typing.Any]) -> None:
    # given
    options = expected['options']
    del expected['options']

    # when
    actual = api.trakit(value, options)

    # then
    assert to_text(actual) == expected
