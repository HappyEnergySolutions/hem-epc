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

from hem_core.input_output.input import Input, SpaceHeatSystemWetDistribution, ControlChargeTarget  # noqa: E402  # Needs sys.path altered first
from hem_core.schema_utils import write_schema_files  # noqa: E402


class TestInput(unittest.TestCase):
    """Test class for core Input validation and schema generation."""

    def _load_base_demo_file(self):
        """Helper method to load a base demo file."""
        demo_files_dir = PATH_ROOT / "test" / "demo_files" / "core"
        demo_files = list(demo_files_dir.glob("*.json"))
        demo_file_path = demo_files[0]
        with open(demo_file_path, "r") as f:
            return json.load(f)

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

    def test_validate_shower_waste_water_heat_recovery_systems_empty(self):
        """Test WWHRS validation with empty configuration."""
        base_input = self._load_base_demo_file()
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
        base_input = self._load_base_demo_file()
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
        base_input = self._load_base_demo_file()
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

    def test_validate_exhaust_air_heat_pump_ventilation_compatibility_valid_combinations(self):
        """Test that compatible exhaust air heat pump and ventilation combinations pass validation."""
        valid_combinations = [
            ("ExhaustAirMEV", "MVHR"),
            ("ExhaustAirMEV", "Centralised continuous MEV"),
            ("ExhaustAirMVHR", "MVHR"),
            ("ExhaustAirMixed", "MVHR"),
        ]

        for source_type, vent_type in valid_combinations:
            base_input = self._load_base_demo_file()
            modified_input = self._create_exhaust_air_heat_pump_config(
                base_input, source_type, vent_type
            )
            # Should not raise any exception
            validated_input = Input.model_validate(modified_input)
            assert isinstance(validated_input, Input)

    def test_validate_exhaust_air_heat_pump_ventilation_compatibility_invalid_combinations(self):
        """Test that incompatible exhaust air heat pump and ventilation combinations fail validation."""
        invalid_combinations = [
            ("ExhaustAirMEV", "Intermittent MEV"),
            ("ExhaustAirMEV", "Decentralised continuous MEV"),
            ("ExhaustAirMVHR", "Intermittent MEV"),
            ("ExhaustAirMixed", "Decentralised continuous MEV"),
        ]

        for source_type, vent_type in invalid_combinations:
            base_input = self._load_base_demo_file()
            modified_input = self._create_exhaust_air_heat_pump_config(
                base_input, source_type, vent_type
            )
            with pytest.raises(Exception) as excinfo:
                Input.model_validate(modified_input)
            error_message = str(excinfo.value)
            assert "System incompatibilities found" in error_message
            assert source_type in error_message
            assert vent_type in error_message

    def test_validate_exhaust_air_heat_pump_ventilation_compatibility_edge_cases(self):
        """Test edge cases where validation should pass regardless of configuration."""
        # Test case 1: No heat pumps
        base_input = self._load_base_demo_file()
        modified_input = base_input.copy()
        modified_input["InfiltrationVentilation"]["MechanicalVentilation"] = {
            "mechvent1": self._create_ventilation_config("Intermittent MEV")
        }
        # Should not raise any exception
        validated_input = Input.model_validate(modified_input)
        assert isinstance(validated_input, Input)

        # Test case 2: No mechanical ventilation
        base_input = self._load_base_demo_file()
        modified_input = base_input.copy()
        modified_input["HeatSourceWet"] = self._create_heat_pump_config("ExhaustAirMEV")
        # Should not raise any exception
        validated_input = Input.model_validate(modified_input)
        assert isinstance(validated_input, Input)

    def _create_heat_pump_config(self, source_type):
        """Helper method to create heat pump configuration."""
        return {
            "hp": {
                "type": "HeatPump",
                "EnergySupply": "mains elec",
                "source_type": source_type,
                "sink_type": "Water",
                "backup_ctrl_type": "TopUp",
                "time_delay_backup": 1.0,
                "modulating_control": True,
                "min_modulation_rate_35": 0.35,
                "min_modulation_rate_55": 0.4,
                "time_constant_onoff_operation": 140,
                "temp_return_feed_max": 70.0,
                "temp_lower_operating_limit": -5.0,
                "min_temp_diff_flow_return_for_hp_to_operate": 0.0,
                "var_flow_temp_ctrl_during_test": True,
                "power_heating_circ_pump": 0.015,
                "power_source_circ_pump": 0.010,
                "power_standby": 0.015,
                "power_crankcase_heater": 0.01,
                "power_off": 0.015,
                "power_max_backup": 3.0,
                "MechanicalVentilation": "mechvent1",
                "test_data_EN14825": [self._MINIMAL_TEST_DATA],
            }
        }

    def _create_ventilation_config(self, vent_type):
        """Helper method to create ventilation configuration."""
        return {
            "sup_air_flw_ctrl": "ODA",
            "sup_air_temp_ctrl": "NO_CTRL",
            "vent_type": vent_type,
            "Control": f"{vent_type.replace(' ', '_')}_Control",
            "SFP": 1.5,
            "EnergySupply": "mains elec",
            "design_outdoor_air_flow_rate": 0.5,
        }

    def _create_exhaust_air_heat_pump_config(self, base_input, source_type, vent_type):
        """Helper method to create complete exhaust air heat pump configuration."""
        modified_input = base_input.copy()
        modified_input.update(
            {
                "HeatSourceWet": self._create_heat_pump_config(source_type),
                "InfiltrationVentilation": {
                    **base_input.get("InfiltrationVentilation", {}),
                    "MechanicalVentilation": {
                        "mechvent1": self._create_ventilation_config(vent_type)
                    },
                },
            }
        )
        return modified_input

    # Minimal test data constant
    _MINIMAL_TEST_DATA = {
        "air_flow_rate": 100.0,
        "test_letter": "A",
        "capacity": 8.4,
        "cop": 4.6,
        "degradation_coeff": 0.90,
        "design_flow_temp": 35,
        "temp_outlet": 34,
        "temp_source": 0,
        "temp_test": -7,
    }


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


class TestControlChargeTarget:
    @pytest.fixture
    def valid_example(self) -> ControlChargeTarget:
        return ControlChargeTarget(
            type="ChargeControl",
            charge_level=None,
            external_sensor=None,
            logic_type=None,
            schedule={"main": []},
            start_day=0,
            temp_charge_cut=None,
            temp_charge_cut_delta=None,
            time_series_step=0.1,
        )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            ({"logic_type": "automatic"}, r"logic_type \(automatic\) requires temp_charge_cut"),
            ({"logic_type": "celect"}, r"logic_type \(celect\) requires temp_charge_cut"),
            ({"logic_type": "hhrsh"}, r"logic_type \(hhrsh\) requires temp_charge_cut"),
        ],
    )
    def test_validate_logic_type(
        self, inputs: dict[str, Any], expected_message: str, valid_example: ControlChargeTarget
    ):
        with pytest.raises(ValidationError, match=expected_message):
            ControlChargeTarget(
                **(valid_example.model_dump() | inputs),
            )
