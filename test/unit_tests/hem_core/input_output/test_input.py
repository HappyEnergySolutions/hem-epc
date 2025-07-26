import json

from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from hem_core.input_output.enums import (
    EcoDesignControllerClass,
    MassDistributionClass,
    AirFlowType,
    WasteWaterHeatRecoverySystemType,
    BuildingElementType,
)
from hem_core.input_output.input import (
    Input,
    SpaceHeatSystemWetDistribution,
    ControlChargeTarget,
    ControlSetpointTimer,
    BuildingElementGroundBase,
    BuildingElementTransparent,
    SpaceHeatSystemElectricStorageHeater,
    WasteWaterHeatRecoverySystem,
    FancoilTestData,
)
from hem_core.schema_utils import write_schema_files

PATH_ROOT = Path(__file__).parent.parent.parent.parent.parent
PATH_SCHEMAS = PATH_ROOT / "schemas"


class TestInput:
    """Test class for core Input validation and schema generation."""

    def test_demo_files_validation(self, demo_file: Path):
        """Test that all demo files in core folder validate against the core Input schema."""
        # Try to read the demo file
        with open(demo_file, "r", encoding="utf-8") as file:
            demo_file_json = file.read()

        validated_input = Input.model_validate_json(demo_file_json)
        assert isinstance(validated_input, Input)

    def test_core_input_schema_generation_is_up_to_date(self, tmp_path: Path):
        """
        Test that ensures the core Input JSON schema file is always up-to-date with the Pydantic models.
        This catches schema drift if the models are modified but schemas aren't regenerated.
        """
        core_schema_filename = Path("core-input.json")
        existing_core_input_schema_path = PATH_SCHEMAS / core_schema_filename
        assert existing_core_input_schema_path.exists()

        write_schema_files(schema_path=tmp_path)
        temp_core_schema_path = tmp_path / core_schema_filename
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
        assert isinstance(schema, dict)
        assert "title" in schema
        assert schema["title"] == "Input"
        assert "type" in schema
        assert "properties" in schema
        assert "required" in schema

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
            assert field in required_fields, (
                f"Expected required field '{field}' not found in schema required fields: {required_fields}"
            )

        # Verify properties exist for required fields
        properties = schema.get("properties", {})
        for field in expected_core_fields:
            assert field in properties, (
                f"Required field '{field}' should have a property definition"
            )

    def test_core_input_can_generate_valid_schema(self):
        """Test that core Input can generate a valid JSON schema without errors."""
        schema = Input.model_json_schema()

        # Test that schema is valid JSON by serializing and deserializing
        schema_json = json.dumps(schema)
        parsed_schema = json.loads(schema_json)

        # Basic validation that it's a proper JSON Schema
        assert isinstance(parsed_schema, dict)
        assert len(parsed_schema.get("properties", {})) > 0, (
            "Schema should have at least one property"
        )

    def test_core_schema_contains_expected_definitions(self):
        """Test that the core schema contains expected model definitions."""
        schema = Input.model_json_schema()

        # Check for $defs section (Pydantic v2 style) or definitions (older style)
        definitions = schema.get("$defs") or schema.get("definitions", {})

        assert len(definitions) > 0, "Schema should contain model definitions"

        # Check for some expected model definitions in core schema
        expected_models = ["Zone", "EnergySupply", "SimulationTime", "BuildingElement"]
        found_models = []

        for model_name in expected_models:
            if any(model_name in def_name for def_name in definitions.keys()):
                found_models.append(model_name)

        assert len(found_models) > 0, "Schema should contain definitions for some expected models."

    def test_validate_shower_waste_water_heat_recovery_systems_empty(
        self, baseline_demo_file_dict: Path
    ):
        """Test WWHRS validation with empty configuration."""
        modified_input = baseline_demo_file_dict | {"WWHRS": None, "HotWaterDemand": {}}
        validated_input = Input.model_validate(modified_input)
        assert isinstance(validated_input, Input)

    def test_validate_shower_waste_water_heat_recovery_systems_valid_mixer_shower(
        self, baseline_demo_file_dict: dict
    ):
        """Test WWHRS validation with valid mixer shower configuration."""
        modified_input = baseline_demo_file_dict | {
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
        validated_input = Input.model_validate(modified_input)
        assert isinstance(validated_input, Input)

    def test_validate_shower_waste_water_heat_recovery_systems_invalid_reference(
        self, baseline_demo_file_dict: dict
    ):
        """Test WWHRS validation with invalid WWHRS reference."""
        modified_input = baseline_demo_file_dict | {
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
        with pytest.raises(ValidationError, match="WWHRS"):
            Input.model_validate(modified_input)

    def test_validate_exhaust_air_heat_pump_ventilation_compatibility_valid_combinations(
        self, baseline_demo_file_dict: dict
    ):
        """Test that compatible exhaust air heat pump and ventilation combinations pass validation."""
        valid_combinations = [
            ("ExhaustAirMEV", "MVHR"),
            ("ExhaustAirMEV", "Centralised continuous MEV"),
            ("ExhaustAirMVHR", "MVHR"),
            ("ExhaustAirMixed", "MVHR"),
        ]

        for source_type, vent_type in valid_combinations:
            modified_input = self._create_exhaust_air_heat_pump_config(
                baseline_demo_file_dict, source_type, vent_type
            )
            # Should not raise any exception
            validated_input = Input.model_validate(modified_input)
            assert isinstance(validated_input, Input)

    def test_validate_exhaust_air_heat_pump_ventilation_compatibility_invalid_combinations(
        self, baseline_demo_file_dict: dict
    ):
        """Test that incompatible exhaust air heat pump and ventilation combinations fail validation."""
        invalid_combinations = [
            ("ExhaustAirMEV", "Intermittent MEV"),
            ("ExhaustAirMEV", "Decentralised continuous MEV"),
            ("ExhaustAirMVHR", "Intermittent MEV"),
            ("ExhaustAirMixed", "Decentralised continuous MEV"),
        ]

        for source_type, vent_type in invalid_combinations:
            modified_input = self._create_exhaust_air_heat_pump_config(
                baseline_demo_file_dict, source_type, vent_type
            )
            with pytest.raises(Exception) as excinfo:
                Input.model_validate(modified_input)
            error_message = str(excinfo.value)
            assert "System incompatibilities found" in error_message
            assert source_type in error_message
            assert vent_type in error_message

    def test_validate_exhaust_air_heat_pump_ventilation_compatibility_edge_cases(
        self, baseline_demo_file_dict: dict
    ):
        """Test edge cases where validation should pass regardless of configuration."""
        # Test case 1: No heat pumps
        modified_input = baseline_demo_file_dict.copy()
        modified_input["InfiltrationVentilation"]["MechanicalVentilation"] = {
            "mechvent1": self._create_ventilation_config("Intermittent MEV")
        }
        # Should not raise any exception
        validated_input = Input.model_validate(modified_input)
        assert isinstance(validated_input, Input)

        # Test case 2: No mechanical ventilation
        modified_input = baseline_demo_file_dict.copy()
        modified_input["HeatSourceWet"] = self._create_heat_pump_config("ExhaustAirMEV")
        modified_input["InfiltrationVentilation"]["MechanicalVentilation"] = {
            "mechvent1": self._create_ventilation_config("Centralised continuous MEV")
        }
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

    @staticmethod
    def _create_ventilation_config(vent_type: str) -> dict[str, Any]:
        """Helper method to create ventilation configuration."""
        # MVHR systems use a different structure
        if vent_type == "MVHR":
            return {
                "sup_air_flw_ctrl": "ODA",
                "sup_air_temp_ctrl": "NO_CTRL",
                "vent_type": vent_type,
                "SFP": 1.5,
                "EnergySupply": "mains elec",
                "design_outdoor_air_flow_rate": 0.5,
                "position_intake": {
                    "orientation360": 180,
                    "pitch": 90,
                    "mid_height_air_flow_path": 3.0,
                },
                "position_exhaust": {
                    "orientation360": 0,
                    "pitch": 90,
                    "mid_height_air_flow_path": 2.0,
                },
                "mvhr_eff": 0.80,
                "mvhr_location": "outside",
                "ductwork": [
                    {
                        "cross_section_shape": "circular",
                        "internal_diameter_mm": 200,
                        "external_diameter_mm": 300,
                        "length": 10.0,
                        "insulation_thermal_conductivity": 0.023,
                        "insulation_thickness_mm": 100,
                        "reflective": False,
                        "duct_type": "supply",
                    },
                    {
                        "cross_section_shape": "circular",
                        "internal_diameter_mm": 200,
                        "external_diameter_mm": 300,
                        "length": 10.0,
                        "insulation_thermal_conductivity": 0.023,
                        "insulation_thickness_mm": 100,
                        "reflective": False,
                        "duct_type": "extract",
                    },
                    {
                        "cross_section_shape": "circular",
                        "internal_diameter_mm": 200,
                        "external_diameter_mm": 300,
                        "length": 10.0,
                        "insulation_thermal_conductivity": 0.023,
                        "insulation_thickness_mm": 100,
                        "reflective": False,
                        "duct_type": "intake",
                    },
                    {
                        "cross_section_shape": "circular",
                        "internal_diameter_mm": 200,
                        "external_diameter_mm": 300,
                        "length": 10.0,
                        "insulation_thermal_conductivity": 0.023,
                        "insulation_thickness_mm": 100,
                        "reflective": False,
                        "duct_type": "exhaust",
                    },
                ],
            }

        # Non-MVHR systems use a single position fields
        return {
            "sup_air_flw_ctrl": "ODA",
            "sup_air_temp_ctrl": "NO_CTRL",
            "vent_type": vent_type,
            "Control": f"{vent_type.replace(' ', '_')}_Control",
            "SFP": 1.5,
            "EnergySupply": "mains elec",
            "design_outdoor_air_flow_rate": 0.5,
            "orientation360": 180,
            "pitch": 90,
            "mid_height_air_flow_path": 2,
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


class TestControlSetpointTimerValidation:
    """Test validation for ControlSetpointTimer setpoint bounds."""

    @pytest.fixture
    def base_data(self):
        """Set up common test data."""
        return {
            "type": "SetpointTimeControl",
            "start_day": 0,
            "time_series_step": 1.0,
            "schedule": {"main": [{"value": 21.0, "repeat": 24}]},
        }

    def test_valid_setpoint_bounds(self, base_data):
        """Test that valid setpoint bounds pass validation."""
        data = base_data.copy()
        data.update({"setpoint_min": 18.0, "setpoint_max": 25.0})

        control = ControlSetpointTimer.model_validate(data)
        assert control.setpoint_min == 18.0
        assert control.setpoint_max == 25.0

    def test_invalid_setpoint_bounds(self, base_data):
        """Test that invalid setpoint bounds fail validation."""
        data = base_data.copy()
        data.update(
            {
                "setpoint_min": 18.0,
                "setpoint_max": 18.0,  # Equal to min - should fail
            }
        )

        with pytest.raises(ValueError, match="setpoint_max must be greater than setpoint_min"):
            ControlSetpointTimer.model_validate(data)


class TestWasteWaterHeatRecoverySystem:
    @pytest.fixture
    def valid_example(self) -> WasteWaterHeatRecoverySystem:
        return WasteWaterHeatRecoverySystem(
            type=WasteWaterHeatRecoverySystemType.INSTANTANEOUS_SYSTEM_A,
            ColdWaterSource="header tank",
            efficiencies=[],
            flow_rates=[],
            utilisation_factor=1,
        )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            (
                {"efficiencies": [1, 2, 3], "flow_rates": [1, 2, 3, 4]},
                "flow_rates and efficiencies must have the same length",
            ),
        ],
    )
    def test_validate_flow_rates_and_efficiencies_length(
        self,
        inputs: dict[str, Any],
        expected_message: str,
        valid_example: WasteWaterHeatRecoverySystem,
    ):
        with pytest.raises(ValidationError, match=expected_message):
            WasteWaterHeatRecoverySystem(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )


class TestBuildingElementGroundBase:
    @pytest.fixture
    def valid_example(self) -> BuildingElementGroundBase:
        return BuildingElementGroundBase(
            area=20.0,
            total_area=15.0,
            perimeter=16.0,
            areal_heat_capacity=19200,
            u_value=1.4,
            psi_wall_floor_junc=0.5,
            mass_distribution_class=MassDistributionClass.I,
            pitch=90,
            thickness_walls=0.2,
            height_upper_surface=None,
            shield_fact_location=None,
            thermal_resistance_floor_construction=0.2,
            type="BuildingElementGround",
        )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            (
                {"u_value": 1, "thermal_resistance_floor_construction": 1},
                "r_vi should be greater than zero. check u-value and thermal_resistance_floor_construction inputs for floors",
            ),
        ],
    )
    def test_validate_u_value_and_thermal_resistance_floor_construction(
        self,
        inputs: dict[str, Any],
        expected_message: str,
        valid_example: BuildingElementGroundBase,
    ):
        with pytest.raises(ValidationError, match=expected_message):
            BuildingElementGroundBase(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )


class TestBuildingElementTransparent:
    @pytest.fixture
    def valid_example(self) -> BuildingElementTransparent:
        return BuildingElementTransparent(
            mass_distribution_class=MassDistributionClass.I,
            areal_heat_capacity=None,
            u_value=None,
            pitch=45,
            area=None,
            max_window_open_area=3,
            height=10,
            width=5,
            window_part_list=[],
            mid_height=40,
            shading=[],
            g_value=10,
            free_area_height=1.6,
            frame_area_fraction=0.25,
            base_height=10,
            type=BuildingElementType.TRANSPARENT,
            thermal_resistance_construction=0.74,
        )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            (
                {"max_window_open_area": 9999, "width": 5, "height": 10},
                "max_window_open_area must be less than or equal to the area",
            ),
        ],
    )
    def test_validate_max_window_open_area(
        self,
        inputs: dict[str, Any],
        expected_message: str,
        valid_example: BuildingElementTransparent,
    ):
        with pytest.raises(ValidationError, match=expected_message):
            BuildingElementTransparent(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )


class TestSpaceHeatSystemElectricStorageHeater:
    @pytest.fixture
    def valid_example(self) -> SpaceHeatSystemElectricStorageHeater:
        return SpaceHeatSystemElectricStorageHeater(
            type="ElecStorageHeater",
            ControlCharger="control_charger_test",
            ESH_max_output=[[0.0, 0.0], [0.5, 1.5], [1.0, 3.0]],
            ESH_min_output=[[0.0, 0.0], [0.5, 0.02], [1.0, 0.05]],
            EnergySupply="energy_supply_test",
            air_flow_type=AirFlowType.FAN_ASSISTED,
            Control="control_test",
            storage_capacity=20,
            Zone="zone_test",
            rated_power_instant=2.5,
            pwr_in=3.7,
            n_units=1,
            frac_convective=0.2,
            fan_pwr=11.0,
        )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            (
                {"ESH_max_output": [[0.2, 0.0], [0.5, 1.5], [0.7, 0.02], [1.0, 3.0]]},
                r"The first SOC value in esh_max_output must be 0.0 \(fully discharged\).",
            ),
            (
                {"ESH_max_output": [[0.0, 0.0], [0.5, 1.5], [0.7, 0.02], [0.9, 3.0]]},
                r"The last SOC value in esh_max_output must be 1.0 \(fully charged\).",
            ),
            (
                {"ESH_max_output": [[0.0, 0.0], [0.5, 1.5], [0.3, 0.02], [1.0, 3.0]]},
                r"esh_max_output SOC values must be in increasing order \(from 0.0 to 1.0\).",
            ),
            (
                {"ESH_min_output": [[0.2, 0.0], [0.5, 0.02], [0.7, 0.02], [1.0, 0.05]]},
                r"The first SOC value in esh_min_output must be 0.0 \(fully discharged\).",
            ),
            (
                {"ESH_min_output": [[0.0, 0.0], [0.5, 0.02], [0.7, 0.02], [0.9, 0.05]]},
                r"The last SOC value in esh_min_output must be 1.0 \(fully charged\).",
            ),
            (
                {"ESH_min_output": [[0.0, 0.0], [0.5, 0.02], [0.3, 0.02], [1.0, 0.05]]},
                r"esh_min_output SOC values must be in increasing order \(from 0.0 to 1.0\).",
            ),
        ],
    )
    def test_validate_esh_output(
        self,
        inputs: dict[str, Any],
        expected_message: str,
        valid_example: SpaceHeatSystemElectricStorageHeater,
    ):
        with pytest.raises(ValidationError, match=expected_message):
            SpaceHeatSystemElectricStorageHeater(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )


class TestFancoilTestData:
    @pytest.fixture
    def valid_example(self) -> FancoilTestData:
        return FancoilTestData(
            fan_speed_data=[
                {"temperature_diff": 80.0, "power_output": [2.7, 3.6, 5, 5.3, 6.2, 7.4]},
                {"temperature_diff": 70.0, "power_output": [2.3, 3.1, 4.2, 4.5, 5.3, 6.3]},
                {"temperature_diff": 60.0, "power_output": [1.9, 2.6, 3.5, 3.8, 4.4, 5.3]},
                {"temperature_diff": 50.0, "power_output": [1.5, 2, 2.8, 3, 3.5, 4.2]},
                {"temperature_diff": 40.0, "power_output": [1.1, 1.5, 2.05, 2.25, 2.6, 3.15]},
                {"temperature_diff": 30.0, "power_output": [0.7, 0.97, 1.32, 1.49, 1.7, 2.09]},
                {"temperature_diff": 20.0, "power_output": [0.3, 0.44, 0.59, 0.73, 0.8, 1.03]},
                {"temperature_diff": 10.0, "power_output": [0, 0, 0, 0, 0, 0]},
            ],
            fan_power_W=[15, 19, 25, 33, 43, 56],
        )

    @pytest.mark.parametrize(
        "inputs, expected_message",
        [
            (
                {
                    "fan_speed_data": [
                        {"temperature_diff": 80.0, "power_output": [2, 4, 6, 8, 9, 11]},
                        {"temperature_diff": 70.0, "power_output": [2, 4, 6, 8, 9]},
                    ]
                },
                "Fan speed lists of fancoil manufacturer data differ in length",
            ),
            (
                {
                    "fan_speed_data": [
                        {"temperature_diff": 80.0, "power_output": [2, 4, 6, 8, 9]},
                        {"temperature_diff": 70.0, "power_output": [2, 4, 6, 8, 9]},
                    ],
                    "fan_power_W": [15, 19, 25, 33, 43, 56],
                },
                "Fan power data length does not match the length of fan speed data",
            ),
        ],
    )
    def test_validate_lists_length(
        self, inputs: dict[str, Any], expected_message: str, valid_example: FancoilTestData
    ):
        with pytest.raises(ValidationError, match=expected_message):
            FancoilTestData(
                **(valid_example.model_dump(by_alias=True) | inputs),
            )
