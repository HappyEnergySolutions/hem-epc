# Developer documentation

## Development tools
The key development tools used for HEM Core are:

- `uv` is used for manging dependencies, the virtual environment, and installing different Python versions for compatibility testing.
- `pre-commit` is used for enforcing linting checks etc
- `ruff` is used for linting and formatting
- `pytest` is used for running unit and end-to-end tests

`uv` will install all of these as development dependencies.

### Example commands
- Unless otherwise stated, example commands should be run from the top directory of the project.
- Windows/Unix file paths
  - Where commands are otherwise identical between Windows/Unix, the documentation uses `unix/style/file/paths`.
  - Simply substitute `\` for running them on Windows.
  - Where Windows requires separate commands, these will be documented fully.

# Python virtual environment
We use `uv` to manage creating the virtual environment with `uv sync`.

Some of our pre-commit hooks depend on the virtual environment path being `uv`'s default: `.venv`.

# Dependencies
Because HEM needs to produce consistent calculations, we define our primary dependencies as exact versions,
even though `uv` also locks exact versions.

This forces us to consciously pick, set and test new dependency versions, and avoids `uv` locking to some intermediary
version to resolve the dependency tree.

## Upgrading dependencies

```shell
uv lock --upgrade
```
This will update all packages, within any constraints set in `pyproject.toml`.

# Tests
This project has unit-tests and end-to-end tests, and both are run using [pytest](https://docs.pytest.org/en/stable/).

## Unit tests
The unit tests can be run with:
```shell
pytest test/unit_tests/
```

To run specific tests, you can filter by both file-path:
```shell
pytest test/unit_tests/core/test_ductwork.py
```
But also by test class/name or even keywords, using pytest's `-k` filter.

E.g:
```shell
pytest -k "Duct"
```


### Skipping JSON validation tests during development
To skip JSON validation tests (demo file validation and schema generation) during development, set the `SKIP_JSON_VALIDATION` environment variable:

Ubuntu:
```shell
SKIP_JSON_VALIDATION=1 python3 -m unittest discover test/
```

Windows (Command Prompt):
```shell
set SKIP_JSON_VALIDATION=1
python -m unittest discover test\
```
Windows (PowerShell):
```shell
$env:SKIP_JSON_VALIDATION = "1"
python -m unittest discover test\
```

## End-to-end tests
In order to run the end-to-end tests, run the following:

```shell
pytest test/e2e
```

The results in the expected_results folder were generated using:

* Python 3.12
* The library versions specified in `requirements_3-12.txt`
* The `London_weather_CIBSE_format.csv` weather file in the `test/demo_files/` folder

Make sure that the number of tests that ran is greater than zero. If any of the tests failed, the
output from running the pytest module should indicate the issue(s) that need to be resolved.

# Running using Cython
[Cython](https://cython.org/) can be used to compile Python code to C, to improve the runtime of HEM.
To do this you need to run slightly different commands.

Before running make sure you have activated the Virtual Environment and installed dependencies.
Then you run the following commands to convert and run the C version of HEM.

## Ubuntu:
1. Convert specific .py files to C using Cython and save them to a new directory called "build_directory":

```shell
python setup.py build_ext --inplace
```

2. Then you can run HEM with a similar command, but looking at the build_directory/ rather than src/:

```shell
python3 build_directory/hem.py test/demo_files/core/demo.json --epw-file /path/to/weather_files/GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw
```

## Windows:
1. Convert specific .py files to C using Cython and save them to a new directory called "build_directory":

```shell
python setup.py build_ext --inplace
```

2. Then you can run HEM with a similar command, but looking at the build_directory/ rather than src/:

```shell
python build_directory\hem.py test\demo_files\core\demo.json --epw-file C:\path\to\weather_files\GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw
```

# Linting

We use an AzureDevOps pipeline to enforce linting and formatting checks.

## Ruff

We use [Ruff](https://docs.astral.sh/ruff/) for linting and auto-formatting python code.
(Some files are excluded until we have full test-coverage and then fix any linting issues)

If your IDE has a [Ruff integration](https://docs.astral.sh/ruff/editors/) then it can
run Ruff automatically whilst editing, so you'll see it reformat your code and highlight
any linting errors as you work.

## pre-commit
We use [pre-commit](https://pre-commit.com/) to run our linting checks before commit/push,
to avoid re-running AzureDevOps pipelines and eating through the usage quota.

pre-commit is also configured to run `uv sync` on git checkout/merge/rebase, if the
`uv.lock` file has changed, which in most cases should mean you will always have
the latest dependencies installed.

*NB:* This will remove any packages you might have manually installed in your virtual-environment.

*Installing pre-commit*
You will need a system level installation of [git](https://git-scm.com/), so if you are
only using an IDE-plugin then you will also need to install git on your system.

You will then need to run (once):
```shell
uv run pre-commit install
```

After that, any git commit/push actions should trigger the hooks.
