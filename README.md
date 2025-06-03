# Introduction
The Home Energy Model (HEM) is the UK Government’s proposed National Calculation Methodology
for assessing the energy performance of dwellings. HEM was previously known as SAP 11 and any
references to SAP 11 should be interpreted as references to HEM.

Please note that HEM is currently in development and should not be used for any official purpose.

# Getting Started

## Supported platforms
This program has been tested on the following platforms:

- Python 3.12 running on Ubuntu 24.04
- Python 3.12 running on Microsoft Windows 11

## Installing dependencies
In order to run the code in this repository, it is recommended that you set up a Python Virtual
Environment and install the dependencies listed in the relevant requirements file.

You can do this as follows: with the top level of the repository as your working directory, set up
the Virtual Environment by running:

	# Python 3.12 on Ubuntu 24.04:
	python3 -m venv venv
	source ./venv/bin/activate
	pip install -r requirements_3-12.txt

	# Python 3.12 on Windows 11:
	python -m venv venv
	venv\Scripts\activate
	pip install -r requirements_3-12.txt

## Running calculations
To run the program, activate the Virtual Environment if it is not active already, and run the hem.py
file, e.g. (assuming the working directory is the top-level folder of the repository):

	# Ubuntu:
	python3 src/hem.py test/demo_files/core/demo.json --epw-file /path/to/weather_files/GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw

	# Windows:
	python src\hem.py test\demo_files\core\demo.json --epw-file C:\path\to\weather_files\GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw

Note that the above requires an entire year's weather data to be provided in a weather file.
In this example, this is provided in EnergyPlus (epw) format, but HEM also accepts weather files in
CIBSE weather file format, using the `--CIBSE-weather-file` flag in place of the `--epw-file` flag.
It is also possible to specify the weather data in the input file directly, in which case a separate
weather file is not required. This repository does not provide any weather files but files in .epw
format can be downloaded from [climate.onebuilding.org](https://climate.onebuilding.org).

Note that where the input file specifies an electric battery that can be charged from the grid, the
input file specifies the name of an electricity tariff for which data must be provided in a separate
file, e.g.:

	# Ubuntu:
	python3 src/hem.py test/demo_files/core/demo_elec_battery.json --tariff-file test/demo_files/tariff_data_demo_files_24timesteps.csv --epw-file /path/to/weather_files/GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw

	# Windows:
	python src\hem.py test\demo_files\core\demo_elec_battery.json --tariff-file test\demo_files\tariff_data_demo_files_24timesteps.csv --epw-file C:\path\to\weather_files\GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw

The tariff file can provide data for more than one tariff, with the name of the tariff specified at
the top of each column, and HEM will look up the column where the heading matches the name of the
tariff specified in the input file. The timestep of the data in the tariff file must match the
timestep of the simulation being run, and the data in the tariff file must start at the same
timestep as the simulation being run. For example, if running a half-hourly simulation starting on
1st July, then the tariff file must contain half-hourly data starting on 1st July. Two example
tariff files are provided in test/demo_files for use with the example json files provided:

* `tariff_data_demo_files_24timesteps.csv` provides hourly tariff data for 24 hours
* `tariff_data_25-06-2024.csv` provides half-hourly tariff data for an entire year

### Running with wrappers
To run the calculation with a pre-/post-processing wrapper, add the appropriate wrapper flag to the
command line (note that the inputs required in the input file may be slightly different than when
running just the core calculation). For example, to run the simulation with Future Homes Standard
assumptions:

	# Ubuntu:
	python3 src/hem.py test/demo_files/wrappers/future_homes_standard/demo_FHS.json --future-homes-standard --tariff-file test/demo_files/tariff_data_25-06-2024.csv --epw-file /path/to/weather_files/GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw

	# Windows:
	python src\hem.py test\demo_files\wrappers\future_homes_standard\demo_FHS.json --future-homes-standard --tariff-file test\demo_files\tariff_data_25-06-2024.csv --epw-file C:\path\to\weather_files\GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw

Note that this particular input file also requires a tariff file to be provided, but this will not
always be the case.

### Full list of command-line options
For a full list of command-line options, run the following:

	# Ubuntu:
	python3 src/hem.py --help

	# Windows:
	python src\hem.py --help

### Outputs
For each input file, HEM creates a results directory in the same directory as the input file, and saves
output files to this directory. The name of the output directory is based on the name of the input
file, with the file extension removed and "\_\_results" added to the end, so for example if the input
file is `test/demo_files/core/demo.json` then the outputs will be written to the folder
`test/demo_files/core/demo__results/` along with a copy of the input file that produced those
results. The names of the output files all start with the name of the input file (with the file
extension removed), followed by whether the file contains core calculation results ("\_\_core\_\_") or
wrapper results (e.g. "\_\_FHS\_\_" for the Future Homes Standard wrapper), followed by the name of the
specific output file.


# Build and Test
## Unit tests
This project makes use of the unittest module in the Python standard library.

To run all unit tests (with the top level of the repository as your working directory), run:

	# Ubuntu:
	python3 -m unittest discover test/

	# Windows:
	python -m unittest discover test\

### Skipping JSON validation tests during development
To skip JSON validation tests (demo file validation and schema generation) during development, set the `SKIP_JSON_VALIDATION` environment variable:

	# Ubuntu:
	SKIP_JSON_VALIDATION=1 python3 -m unittest discover test/

	# Windows (Command Prompt):
	set SKIP_JSON_VALIDATION=1
	python -m unittest discover test\

	# Windows (PowerShell):
	$env:SKIP_JSON_VALIDATION = "1"
	python -m unittest discover test\


If the tests were successful, you should see output that looks similar to the below:

	Ran 4 tests in 0.001s

	OK

## End-to-end tests

In order to run the end-to-end tests you will require the environment variable HEM_WEATHER_FILE to
be set up pointing to the weather file to be used:

	# Ubuntu:
	export HEM_WEATHER_FILE=<path to the weather filename>
	pytest test/e2e

	# Windows:
	set HEM_WEATHER_FILE=<path to the weather filename>
	pytest test\e2e

The results in the expected_results/core folder were generated using:

* Python 3.12
* The library versions specified in `requirements_3-12.txt`
* The `Leeds_TRY_2020High50_.csv` weather file from CIBSE

The results in the expected_results/wrappers/future_homes_standard folder were generated using:

* Python 3.12 in a container running debian bullseye on an AWS t3.large instance using an Ubuntu 20.04 AMI
* The library versions specified in `requirements_3-12.txt`
* The `test/demo_files/London_weather_CIBSE_format.csv` weather file from MIDAS Open data (CIBSE format)

Make sure that the number of tests that ran is greater than zero. If any of the tests failed, the
output from running the pytest module should indicate the issue(s) that need to be resolved.

## Running using Cython
Cython can be used to compile Python code to C to improve the runtime of HEM. To do this you need to run slightly different commands.

Before running make sure you have activated the Virtual Environment and installed dependencies.
Then you run the following commands to convert and run the C version of HEM.

### Ubuntu:
1. Convert specific .py files to C using Cython and save them to a new directory called "build_directory":

	```python3 setup.py build_ext --inplace```

2. Then you can run HEM with a similar command, but looking at the build_directory/ rather than src/:

	```python3 build_directory/hem.py test/demo_files/core/demo.json --epw-file /path/to/weather_files/GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw```

### Windows:
1. Convert specific .py files to C using Cython and save them to a new directory called "build_directory":

	```python setup.py build_ext --inplace```

2. Then you can run HEM with a similar command, but looking at the build_directory/ rather than src/:

	```python build_directory\hem.py test\demo_files\core\demo.json --epw-file C:\path\to\weather_files\GBR_ENG_Leeds.Wea.Ctr.033470_TMYx.epw```

## Linting checks

We use an AzureDevOps pipeline to enforce linting and formatting checks.

We use [pre-commit](https://pre-commit.com/) to run our linting checks before commit/push,
to avoid re-running AzureDevOps pipelines and eating through the usage quota.

### Installing pre-commit
You will need a system level installation of [git](https://git-scm.com/), so if you are
only using an IDE-plugin then you will also need to install git on your system.

You will then need to run (once) from within your python virtual environment:
```shell
pre-commit install
```

After that, any git commit/push actions should run our pre-commit checks.

## Linting

We use [Ruff](https://docs.astral.sh/ruff/) for linting and auto-formatting python code.
(Some files are excluded until we have full test-coverage and then fix any linting issues)

# Contribute
HEM is currently not at a stage where we are in a position to accept external contributions
to the codebase.

# Licence
This software is available under the [MIT License](LICENCE).
