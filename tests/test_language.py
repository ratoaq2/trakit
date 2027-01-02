import typing

import pytest

from trakit import TrakItApi

from . import parameters_from_yaml, to_text


@pytest.mark.parametrize('value, expected', parameters_from_yaml(__file__, 'user_config'))
def test_user_config(value: str, expected: typing.Mapping[str, typing.Any]) -> None:
    # given
    api = TrakItApi(expected['config'])

    # when
    actual = api.trakit(value)

    # then
    assert to_text(actual) == expected['guess']


def test_two_configs_do_not_mix() -> None:
    # given
    api = TrakItApi()
    TrakItApi({'languages': {'Inglese': 'eng'}})

    # when
    actual = api.trakit('Inglese')

    # then
    assert actual == {}
