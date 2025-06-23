import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from hem_core.input_output.enums import (
    EcoDesignControllerClass,
)

# Add the src directory to Python path so we can import modules
PATH_ROOT = Path(__file__).parent.parent.parent.parent.parent
PATH_SCHEMAS = PATH_ROOT / "schemas"
PATH_SRC = PATH_ROOT / "src"

sys.path.insert(0, str(PATH_SRC))

from hem_core.input_output.input import Input, SpaceHeatSystemWetDistribution, BoilerBase  # noqa: E402  # Needs sys.path altered first
from hem_core.schema_utils import write_schema_files  # noqa: E402


class TestInput(unittest.TestCase):
    """Test class for core Input validation and schema generation."""

    def test_demo_files_validation(self):
        """Test that all demo files in core folder validate against the core Input schema."""

        # Define the directory containing demo files
        demo_files_dir = PATH_ROOT / "test" / "demo_files" / "core"

        # Check if the demo files directory exists
        if not demo_files_dir.exists():
            self.fail(
                f"Demo files directory not found at: {demo_files_dir}\n"
                f"Please ensure your core demo files directory exists at this location."
            )

        # Find all JSON files in the directory
        json_files = list(demo_files_dir.glob("*.json"))

        if not json_files:
            self.fail(
                f"No JSON files found in demo files directory: {demo_files_dir}\n"
                f"Please ensure there are .json demo files in this directory."
            )

        print(f"[DIR] Found {len(json_files)} JSON file(s) in {demo_files_dir}")

        validation_results = []

        # Test each JSON file
        for demo_file_path in sorted(json_files):
            print(f"[FILE] Testing file: {demo_file_path.name}")

            try:
                # Try to read the demo file
                with open(demo_file_path, "r", encoding="utf-8") as f:
                    demo_data = f.read()

                # Validate using core Input model
                try:
                    validated_input = Input.model_validate_json(demo_data)
                    print(f"[PASS] {demo_file_path.name}: Validation successful")

                    # Optional: Print some basic info about the validated data
                    if hasattr(validated_input, "zone"):
                        zone_count = len(validated_input.zone) if validated_input.zone else 0
                        print(f"   [STATS] Number of zones: {zone_count}")

                    validation_results.append((demo_file_path.name, True, None))

                except Exception as validation_error:
                    error_msg = f"[FAIL] {demo_file_path.name}: Validation failed\n   Error: {validation_error}"
                    print(error_msg)
                    validation_results.append((demo_file_path.name, False, str(validation_error)))

            except (IOError, UnicodeDecodeError) as read_error:
                error_msg = (
                    f"[FAIL] {demo_file_path.name}: Could not read file\n   Error: {read_error}"
                )
                print(error_msg)
                validation_results.append((demo_file_path.name, False, str(read_error)))

            except json.JSONDecodeError as json_error:
                error_msg = f"[FAIL] {demo_file_path.name}: Invalid JSON\n   Error: {json_error}"
                print(error_msg)
                validation_results.append((demo_file_path.name, False, str(json_error)))

        # Summary
        successful_files = [result for result in validation_results if result[1]]
        failed_files = [result for result in validation_results if not result[1]]

        print("\n[STATS] Validation Summary:")
        print(f"   [PASS] Successful: {len(successful_files)}/{len(validation_results)} files")
        if failed_files:
            print(f"   [FAIL] Failed: {len(failed_files)} files")
            for file_name, _, _error in failed_files:
                print(f"      - {file_name}")

        # Fail the test if any files failed validation
        if failed_files:
            failed_details = "\n".join(
                [f"  • {file_name}: {error}" for file_name, _, error in failed_files]
            )
            self.fail(
                f"One or more demo files failed validation:\n{failed_details}\n\n"
                f"Please update the failing demo files to match the current core Input schema."
            )

    def test_core_input_schema_generation_is_up_to_date(self):
        """
        Test that ensures the core Input JSON schema file is always up-to-date with the Pydantic models.
        This catches schema drift if the models are modified but schemas aren't regenerated.
        """
        core_schema_filename = Path("core-input.json")
        existing_core_input_schema_path = PATH_SCHEMAS / core_schema_filename
        assert existing_core_input_schema_path.exists()

        temp_dir = self.enterContext(tempfile.TemporaryDirectory())
        write_schema_files(schema_path=temp_dir)
        temp_core_schema_path = temp_dir / core_schema_filename
        assert temp_core_schema_path.exists(), f"Temporary {core_schema_filename} was not written"

        # The schemas should be identical.
        with open(existing_core_input_schema_path) as file:
            existing_core_input_schema_str = file.read()
        with open(temp_core_schema_path) as file:
            temp_core_schema_str = file.read()

        assert temp_core_schema_str == existing_core_input_schema_str

    def test_core_input_schema_structure_validation(self):
        """Test that the core Input schema has the expected structure and required fields."""
        schema = Input.model_json_schema()

        # Basic schema structure validation
        self.assertIsInstance(schema, dict, "Schema should be a dictionary")
        self.assertIn("title", schema, "Schema should have a title")
        self.assertEqual(schema["title"], "Input", "Schema title should be 'Input'")
        self.assertIn("type", schema, "Schema should have a type")
        self.assertIn("properties", schema, "Schema should have properties")
        self.assertIn("required", schema, "Schema should have required fields")

        # Check that key required fields are present in core Input schema
        # NOTE: Using actual PascalCase field names from the schema (not snake_case)
        required_fields = schema.get("required", [])
        expected_core_fields = [
            "ColdWaterSource",
            "EnergySupply",
            "Events",
            "ExternalConditions",
            "HotWaterDemand",
            "HotWaterSource",
            "InfiltrationVentilation",
            "InternalGains",
            "SimulationTime",
            "Zone",
            "temp_internal_air_static_calcs",
        ]

        for field in expected_core_fields:
            self.assertIn(
                field,
                required_fields,
                f"Expected required field '{field}' not found in schema required fields: {required_fields}",
            )

        # Verify properties exist for required fields
        properties = schema.get("properties", {})
        for field in expected_core_fields:
            self.assertIn(
                field, properties, f"Required field '{field}' should have a property definition"
            )

    def test_core_models_can_be_imported(self):
        """Test that core models can be imported successfully and have expected attributes."""
        try:
            # Test importing the main classes from hem_core.input_output.input
            from hem_core.input_output.input import (
                Input,
                Zone,
                EnergySupply,
                SimulationTime,
            )

            # Test that they're actually Pydantic model classes with expected methods
            self.assertTrue(
                hasattr(Input, "model_json_schema"), "Input should have model_json_schema method"
            )
            self.assertTrue(
                hasattr(Zone, "model_fields"), "Zone should have model_fields attribute"
            )
            self.assertTrue(
                hasattr(EnergySupply, "model_fields"),
                "EnergySupply should have model_fields attribute",
            )
            self.assertTrue(
                hasattr(SimulationTime, "model_fields"),
                "SimulationTime should have model_fields attribute",
            )

        except ImportError as e:
            self.fail(f"Failed to import required core models: {e}")

    def test_core_input_can_generate_valid_schema(self):
        """Test that core Input can generate a valid JSON schema without errors."""
        try:
            schema = Input.model_json_schema()

            # Test that schema is valid JSON by serializing and deserializing
            schema_json = json.dumps(schema)
            parsed_schema = json.loads(schema_json)

            # Basic validation that it's a proper JSON Schema
            self.assertIsInstance(parsed_schema, dict)
            self.assertGreater(
                len(parsed_schema.get("properties", {})),
                0,
                "Schema should have at least one property",
            )

        except Exception as e:
            self.fail(f"Failed to generate or serialize core schema: {e}")

    def test_core_schema_contains_expected_definitions(self):
        """Test that the core schema contains expected model definitions."""
        schema = Input.model_json_schema()

        # Check for $defs section (Pydantic v2 style) or definitions (older style)
        definitions = schema.get("$defs") or schema.get("definitions", {})

        self.assertGreater(len(definitions), 0, "Schema should contain model definitions")

        # Check for some expected model definitions in core schema
        expected_models = ["Zone", "EnergySupply", "SimulationTime", "BuildingElement"]
        found_models = []

        for model_name in expected_models:
            if any(model_name in def_name for def_name in definitions.keys()):
                found_models.append(model_name)

        self.assertGreater(
            len(found_models),
            0,
            f"Schema should contain definitions for some expected models. "
            f"Looking for: {expected_models}, Found definitions: {list(definitions.keys())}",
        )

    # Convert the original pytest WWHRS validation tests to unittest
    def test_validate_shower_waste_water_heat_recovery_systems_empty(self):
        """Test WWHRS validation with empty configuration."""
        # Load a valid demo file as base
        demo_files_dir = PATH_ROOT / "test" / "demo_files" / "core"
        demo_files = list(demo_files_dir.glob("*.json"))

        # Use the first available demo file
        demo_file_path = demo_files[0]

        with open(demo_file_path, "r") as f:
            base_input = json.load(f)

        # Test with empty WWHRS and HotWaterDemand
        modified_input = base_input.copy()
        modified_input.update({"WWHRS": None, "HotWaterDemand": {}})

        try:
            validated_input = Input.model_validate(modified_input)
            self.assertIsInstance(validated_input, Input)
            print("[PASS] WWHRS validation test (empty) passed")
        except Exception as e:
            self.fail(f"Empty WWHRS validation should pass: {e}")

    def test_validate_shower_waste_water_heat_recovery_systems_valid_mixer_shower(self):
        """Test WWHRS validation with valid mixer shower configuration."""
        demo_files_dir = PATH_ROOT / "test" / "demo_files" / "core"
        demo_files = list(demo_files_dir.glob("*.json"))

        # Use the first available demo file
        demo_file_path = demo_files[0]

        with open(demo_file_path, "r") as f:
            base_input = json.load(f)

        # Test with valid mixer shower and WWHRS
        modified_input = base_input.copy()
        modified_input.update(
            {
                "WWHRS": {
                    "WWHRS1": {
                        "ColdWaterSource": "test cold water source name",
                        "efficiencies": [1.0],
                        "flow_rates": [1.0],
                        "type": "WWHRS_InstantaneousSystemA",
                        "utilisation_factor": 1.0,
                    }
                },
                "HotWaterDemand": {
                    "Shower": {
                        "Shower1": {
                            "type": "MixerShower",
                            "ColdWaterSource": "test cold water source name",
                            "flowrate": 15,
                            "WWHRS": "WWHRS1",
                        },
                    },
                },
            }
        )

        try:
            validated_input = Input.model_validate(modified_input)
            self.assertIsInstance(validated_input, Input)
            print("[PASS] WWHRS validation test (valid mixer shower) passed")
        except Exception as e:
            self.fail(f"Valid mixer shower with WWHRS should pass: {e}")

    def test_validate_shower_waste_water_heat_recovery_systems_invalid_reference(self):
        """Test WWHRS validation with invalid WWHRS reference."""
        demo_files_dir = PATH_ROOT / "test" / "demo_files" / "core"
        demo_files = list(demo_files_dir.glob("*.json"))

        # Use the first available demo file
        demo_file_path = demo_files[0]

        with open(demo_file_path, "r") as f:
            base_input = json.load(f)

        # Test with invalid WWHRS reference
        modified_input = base_input.copy()
        modified_input.update(
            {
                "WWHRS": {
                    "WWHRS1": {
                        "ColdWaterSource": "test cold water source name",
                        "efficiencies": [1.0],
                        "flow_rates": [1.0],
                        "type": "WWHRS_InstantaneousSystemA",
                        "utilisation_factor": 1.0,
                    }
                },
                "HotWaterDemand": {
                    "Shower": {
                        "Shower1": {
                            "type": "MixerShower",
                            "ColdWaterSource": "test cold water source name",
                            "flowrate": 15,
                            "WWHRS": "WWHRS1",
                        },
                        "Shower2": {
                            "type": "MixerShower",
                            "ColdWaterSource": "test cold water source name",
                            "flowrate": 15,
                            "WWHRS": "WWHRS2",  # This doesn't exist!
                        },
                    },
                },
            }
        )

        # This should fail validation
        with self.assertRaises(Exception) as context:
            Input.model_validate(modified_input)

        # Check that the error message mentions the missing WWHRS
        error_message = str(context.exception)
        self.assertIn("WWHRS", error_message, "Error should mention WWHRS validation issue")
        print("[PASS] WWHRS validation test (invalid reference) correctly failed")


class TestSpaceHeatSystemWetDistribution:
    @pytest.fixture
    def valid_example(self) -> SpaceHeatSystemWetDistribution:
        return SpaceHeatSystemWetDistribution(
            type="WetDistribution",
            HeatSource={"name": "immersion_system_heating"},
            bypass_fraction_recirculated=0.0,
            design_flow_rate=None,
            design_flow_temp=55.0,
            emitters=[
                {"wet_emitter_type": "radiator", "c": 0.08, "n": 1.2, "frac_convective": 0.4}
            ],
            ecodesign_controller={"ecodesign_control_class": EcoDesignControllerClass.CLASS_VI},
            max_flow_rate=18,
            min_flow_rate=3,
            temp_diff_emit_dsgn=10.0,
            thermal_mass=0.14,
            variable_flow=True,
            Control="control_test",
            Zone="zone_test",
        )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            (
                {"variable_flow": True, "min_flow_rate": None, "max_flow_rate": None},
                "Both min_flow_rate and max_flow_rate are required if variable_flow is True.",
            ),
            (
                {"variable_flow": True, "min_flow_rate": 4, "max_flow_rate": None},
                "Both min_flow_rate and max_flow_rate are required if variable_flow is True.",
            ),
            (
                {"variable_flow": True, "min_flow_rate": None, "max_flow_rate": 4},
                "Both min_flow_rate and max_flow_rate are required if variable_flow is True.",
            ),
        ],
    )
    def test_validate_flow_rate(
        self,
        inputs: dict[str, Any],
        expected_message: str,
        valid_example: SpaceHeatSystemWetDistribution,
    ):
        with pytest.raises(ValidationError, match=expected_message):
            SpaceHeatSystemWetDistribution(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            (
                {"variable_flow": False, "design_flow_rate": None},
                "design_flow_rate is required if variable_flow is False.",
            ),
        ],
    )
    def test_validate_design_flow_rate(
        self,
        inputs: dict[str, Any],
        expected_message: str,
        valid_example: SpaceHeatSystemWetDistribution,
    ):
        with pytest.raises(ValidationError, match=expected_message):
            SpaceHeatSystemWetDistribution(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            (
                {"bypass_fraction_recirculated": 2},
                "Input should be less than or equal to 1",
            ),
            (
                {"bypass_fraction_recirculated": -1},
                "Input should be greater than or equal to 0",
            ),
        ],
    )
    def test_validate_bypass_fraction_recirculated(
        self,
        inputs: dict[str, Any],
        expected_message: str,
        valid_example: SpaceHeatSystemWetDistribution,
    ):
        with pytest.raises(ValidationError, match=expected_message):
            SpaceHeatSystemWetDistribution(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )


class TestBoilerBase:
    @pytest.fixture
    def valid_example(self) -> BoilerBase:
        return BoilerBase(
            EnergySupply="mains_gas",
            EnergySupply_aux="mains elec",
            boiler_location="internal",
            efficiency_full_load=0.868,
            efficiency_part_load=0.952,
            electricity_circ_pump=0.0600,
            electricity_full_load=0.0388,
            electricity_part_load=0.0131,
            electricity_standby=0.0244,
            modulation_load=1,
            rated_power=16.85,
        )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            ({"modulation_load": 2}, r"modulation_load cannot be greater than 1"),
        ],
    )
    def test_validate_modulation_load(
        self, inputs: dict[str, Any], expected_message: str, valid_example: BoilerBase
    ):
        with pytest.raises(ValidationError, match=expected_message):
            BoilerBase(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )
