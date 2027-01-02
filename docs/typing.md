# Typing

`mypy --strict` checks all of the repository: `trakit/` and `tests/`. The settings are in `[tool.mypy]`
in `pyproject.toml`.

- Every function has a return type, also `-> None`.
- Type the test fixture data with a `typing.TypedDict`, not with a loose `Mapping[str, str | int]`. See
  `WordFixture` in `tests/test_words.py`.
- Use `typing.Any` only at a real dynamic boundary: the JSON config load (`trakit/config.py`), the YAML
  fixture load, the rows of babelfish (`trakit/codes.py`), and the loose types of rebulk (`Match`,
  `Rebulk`). Do not use it to skip a type.

## The `type: ignore` comments

`trakit/region.py` has two `# type: ignore` comments. They are necessary, because babelfish has the class
`Region` only from version 0.7. Do not add a new blanket ignore without the same level of reason.

## Libraries without stubs

The mypy overrides in `pyproject.toml` list the libraries without stubs.
