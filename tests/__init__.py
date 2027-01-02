import os
import typing

import yaml


def read_yaml(file_path: str) -> typing.Any:
    with open(file_path, encoding='utf-8') as f:
        return yaml.safe_load(f)


def parameters_from_yaml(test_filename: str, test_name: str | None = None) -> list[tuple[typing.Any, typing.Any]]:
    base_path = os.path.splitext(test_filename)[0]
    yml_file = f'{base_path}__{test_name}.yml' if test_name else f'{base_path}.yml'
    data = read_yaml(yml_file)

    return list(data.items())


def to_text(guess: typing.Mapping[typing.Any, typing.Any]) -> dict[str, typing.Any]:
    return {k: _to_tag(v) if k == 'language' else v for k, v in guess.items()}


def _to_tag(language: typing.Any) -> str:
    # the script comes before the country: babelfish 0.7 gives zh-Hans-CN, and older versions give zh-CN-Hans
    code, *subtags = str(language).split('-')
    return '-'.join([code, *sorted(subtags, key=len, reverse=True)])
