import argparse
import io
import json
import logging
import os
import sys
import typing

import babelfish

from trakit import TrakItApi, __version__

logging.basicConfig(stream=sys.stderr, format='%(message)s')
logging.getLogger('trakit').setLevel(logging.WARNING)

logger = logging.getLogger('trakit')


def emit(text: str) -> None:
    """Write data to stdout, or exit with code 1 when stdout cannot be written."""
    try:
        print(text, flush=True)
    except OSError as e:
        # For example, the reader closed the pipe, or the disk is full.
        logger.error('Could not write to stdout: %s', e)
        # Python flushes stdout again at exit. Send the rest to devnull, so that it shows no second error.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(1)


def expected_language(value: str) -> babelfish.Language:
    """Convert an IETF tag to a language. argparse shows the error with no traceback."""
    try:
        return babelfish.Language.fromietf(value)
    except (ValueError, babelfish.LanguageReverseError) as e:
        raise argparse.ArgumentTypeError(f'{value!r} is not a valid language') from e


def build_argument_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    opts = argparse.ArgumentParser(prog='trakit')
    opts.add_argument(
        dest='value',
        help='track title to guess',
        type=str,
    )

    conf_opts = opts.add_argument_group('Configuration')
    conf_opts.add_argument(
        '-l',
        '--expected-language',
        dest='expected_language',
        help='The expected language to be guessed',
        type=expected_language,
    )
    conf_opts.add_argument(
        '-t',
        '--type',
        dest='type',
        help='The input type. Default is trackname',
        choices=['trackname', 'filename'],
    )

    output_opts = opts.add_argument_group('Output')
    output_opts.add_argument(
        '--debug',
        action='store_true',
        dest='debug',
        help='Print information for debugging trakit and for reporting bugs.',
    )
    output_opts.add_argument('-y', '--yaml', action='store_true', dest='yaml', help='Display output in yaml format')

    information_opts = opts.add_argument_group('Information')
    information_opts.add_argument('--version', action='version', version=__version__)

    return opts


def _as_yaml(value: str, info: typing.Mapping[str | None, typing.Any]) -> str:
    """Convert info to string using YAML format."""
    import yaml

    def default_representer(r: yaml.representer.SafeRepresenter, data: typing.Any) -> yaml.ScalarNode:
        return r.represent_scalar('tag:yaml.org,2002:str', str(data))

    yaml.representer.SafeRepresenter.add_representer(babelfish.Language, default_representer)

    return yaml.safe_dump({value: dict(info)}, allow_unicode=True, sort_keys=False)


def _as_json(info: typing.Mapping[str | None, typing.Any]) -> str:
    """Convert info to string using JSON format."""
    return json.dumps(info, ensure_ascii=False, indent=2, default=str)


def dump(value: str, info: typing.Mapping[str | None, typing.Any], opts: argparse.Namespace) -> str:
    """Convert info to string using json or yaml format."""
    if opts.yaml:
        return _as_yaml(value, info)

    return _as_json(info)


def trakit(value: str, opts: argparse.Namespace) -> typing.Mapping[str | None, typing.Any]:
    """Guess the metadata of the value and write it to stdout."""
    logger.debug('trakit %s', __version__)
    options = {k: v for k, v in vars(opts).items() if v is not None}
    info = TrakItApi().trakit(value, options)
    emit(dump(value, info, opts))
    return info


def execute(args: list[str] | None = None) -> typing.Mapping[str | None, typing.Any]:
    """Execute main function for entry point."""
    argument_parser = build_argument_parser()
    args = args or sys.argv[1:]
    opts = argument_parser.parse_args(args)

    if opts.debug:
        logger.setLevel(logging.DEBUG)
        logging.getLogger('rebulk').setLevel(logging.DEBUG)

    return trakit(opts.value, opts)


def main(args: list[str] | None = None) -> None:
    # A program that reads a pipe or a file expects UTF-8. Before Python 3.15, Windows uses the system encoding
    # there, for example cp1252. A terminal keeps its encoding (None).
    # A title may hold characters that the encoding does not have. Escape them, do not fail. stderr already does this.
    if isinstance(sys.stdout, io.TextIOWrapper):
        encoding = None if sys.stdout.isatty() else 'utf-8'
        sys.stdout.reconfigure(encoding=encoding, errors='backslashreplace')

    execute(args)


if __name__ == '__main__':
    main(sys.argv[1:])
