import json
import os
import subprocess
import sys
import typing

import pytest
import yaml

from tests import parameters_from_yaml, to_text
from trakit import __version__
from trakit.__main__ import execute

TITLE = 'Português (Brasil)'


def run_cli(*args: str, **env: str) -> subprocess.CompletedProcess[str]:
    """Run the CLI in a new process, because logging keeps the stream that exists at import time."""
    return subprocess.run(
        [sys.executable, '-m', 'trakit', *args],
        capture_output=True,
        encoding='utf-8',
        env={**os.environ, **env},
        check=False,
    )


@pytest.mark.parametrize('name, data', parameters_from_yaml(__file__, 'main'))
def test_main(name: str, data: typing.Mapping[str, typing.Any]) -> None:
    # given
    args = data['args']
    expected = data['expected']

    # when
    actual = execute(args)

    # then
    assert to_text(actual) == expected


def test_json_output_has_only_data() -> None:
    # when
    result = run_cli(TITLE)

    # then
    assert result.returncode == 0
    assert json.loads(result.stdout) == {'language': 'pt-BR'}
    assert result.stderr == ''


def test_yaml_output_has_only_data() -> None:
    # when
    result = run_cli('-y', TITLE)

    # then
    assert result.returncode == 0
    assert yaml.safe_load(result.stdout) == {TITLE: {'language': 'pt-BR'}}
    assert result.stderr == ''


def test_debug_messages_go_to_stderr() -> None:
    # when
    result = run_cli('--debug', TITLE)

    # then
    assert json.loads(result.stdout) == {'language': 'pt-BR'}
    assert result.stderr.splitlines()[0] == f'trakit {__version__}'
    assert 'Match found' in result.stderr


def test_output_to_a_pipe_is_utf8() -> None:
    # given
    title = 'Português 日本 🎬'

    # when
    # Python 3.15 uses UTF-8 by default. An older Python on Windows uses the encoding of the system.
    result = run_cli('-y', title, PYTHONIOENCODING='cp1252')

    # then
    assert list(yaml.safe_load(result.stdout)) == [title]


def test_invalid_expected_language_is_rejected() -> None:
    # when
    result = run_cli('-l', 'zzzz', TITLE)

    # then
    assert result.returncode == 2
    assert result.stdout == ''
    assert result.stderr.splitlines()[-1] == (
        "trakit: error: argument -l/--expected-language: 'zzzz' is not a valid language"
    )
    assert 'Traceback' not in result.stderr


def test_unknown_two_letter_language_is_rejected() -> None:
    # when
    # babelfish raises a different error for a code with two letters
    result = run_cli('-l', 'jp', TITLE)

    # then
    assert result.returncode == 2
    assert result.stderr.splitlines()[-1] == (
        "trakit: error: argument -l/--expected-language: 'jp' is not a valid language"
    )


def test_invalid_type_is_rejected() -> None:
    # when
    result = run_cli('-t', 'bogus', TITLE)

    # then
    assert result.returncode == 2
    assert result.stdout == ''
    assert "-t/--type: invalid choice: 'bogus'" in result.stderr


def test_import_does_not_change_stdout() -> None:
    # given
    code = 'import sys; before = sys.stdout.errors; import trakit.__main__; print(before == sys.stdout.errors)'

    # when
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, encoding='utf-8', check=True)

    # then
    assert result.stdout.strip() == 'True'


def test_closed_pipe_gives_exit_code_1() -> None:
    # given
    process = subprocess.Popen(
        [sys.executable, '-m', 'trakit', TITLE],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    assert process.stdout and process.stderr

    # when
    process.stdout.close()
    with process.stderr:
        messages = process.stderr.read().splitlines()

    # then
    assert process.wait() == 1
    assert len(messages) == 1
    assert messages[0].startswith('Could not write to stdout')
