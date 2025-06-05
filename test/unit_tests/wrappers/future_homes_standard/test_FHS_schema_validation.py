from copy import deepcopy
import json
import os
import unittest
from wrappers.future_homes_standard.FHS_schema_validation import apply_schema_validation

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup

test_setup()


class TestApplySchemaValidation(unittest.TestCase):
    def setUp(self):
        input_path = os.path.join(os.path.dirname(__file__), "fixtures", "minimal_FHS_input.json")
        with open(input_path, "r") as input_file:
            self.project_dict = json.load(input_file)

    def test_valid_input_does_not_raise(self):
        apply_schema_validation(self.project_dict)

    def test_string_instead_of_number_raises(self):
        self.project_dict["NumberOfBedrooms"] = "2"
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['NumberOfBedrooms']: '2' is not of type 'integer'"""
        )

    def test_value_instead_of_array_raises(self):
        self.project_dict["ExternalConditions"]["shading_segments"] = {
            "number": 1,
            "start360": 0,
            "end360": 45,
        }
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['ExternalConditions', 'shading_segments']: {'number': 1, 'start360': 0, 'end360': 45} is not of type 'array'"""
        )

    def test_multiple_problems_all_included_in_message(self):
        self.project_dict["NumberOfBedrooms"] = "2"
        self.project_dict["ExternalConditions"]["shading_segments"] = {
            "number": 1,
            "start360": 0,
            "end360": 45,
        }
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['ExternalConditions', 'shading_segments']: {'number': 1, 'start360': 0, 'end360': 45} is not of type 'array'
['NumberOfBedrooms']: '2' is not of type 'integer'"""
        )

    def test_incorrect_enum_value_raises(self):
        self.project_dict["HeatingControlType"] = "something invalid"
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['HeatingControlType']: 'something invalid' is not one of ['SeparateTempControl', 'SeparateTimeAndTempControl']"""
        )

    def test_missing_required_value_raises(self):
        self.project_dict["ExternalConditions"].pop("shading_segments")
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['ExternalConditions']: 'shading_segments' is a required property"""
        )

    def test_missing_one_of_raises(self):
        # Oven requires one of kWh_per_cycle, kWh_per_100cycle or kWh_per_annum
        self.project_dict["Appliances"]["Oven"].pop("kWh_per_cycle")
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['Appliances', 'Oven']: {'Energysupply': 'mains elec'} is not valid under any of the given schemas"""
        )

    def test_wildcard_properties(self):
        # Any appliance type starting in 'Clothes' should require a 'kg_load' property
        self.project_dict["Appliances"]["Clothes_drying"] = {"kWh_per_cycle": 12}
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['Appliances', 'Clothes_drying']: 'kg_load' is a required property"""
        )

    def test_if_then_conditions(self):
        # If a shower of type MixerShower then it must have a flow_rate property
        self.project_dict["HotWaterDemand"]["Shower"]["mixer"].pop("flowrate")
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['HotWaterDemand', 'Shower', 'mixer']: 'flowrate' is a required property"""
        )

    def test_if_else_conditions(self):
        # If a shower is not of type MixerShower then it must have a `rated_power` property
        self.project_dict["HotWaterDemand"]["Shower"]["other"] = {
            "type": "InstantElecShower",
            "EnergySupply": "something",
            "ColdWaterSource": "header tank",
        }
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['HotWaterDemand', 'Shower', 'other']: 'rated_power' is a required property"""
        )

    def test_all_of_conditions(self):
        # Within SpaceHeatSystem all systems much meet the requirements for their specific type
        # InstantElecHeater with a missing EnergySupply property
        self.project_dict["SpaceHeatSystem"]["main 1"] = {
            "type": "InstantElecHeater",
            "rated_power": 6.0,
            "frac_convective": 0.4,
        }
        # WetDistribution with missing ESH_min_output and ESH_max_output properties
        self.project_dict["SpaceHeatSystem"]["main 2"] = {
            "type": "ElecStorageHeater",
            "pwr_in": 12,
            "rated_power_instant": 12,
            "storage_capacity": 12,
            "air_flow_type": "fan-assisted",
            "frac_convective": 12,
            "fan_pwr": 12,
            "n_units": 12,
            "EnergySupply": "thing",
            "ControlCharger": "thing",
            "Zone": "thing",
        }
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['SpaceHeatSystem', 'main 1']: 'EnergySupply' is a required property
['SpaceHeatSystem', 'main 2']: 'ESH_min_output' is a required property
['SpaceHeatSystem', 'main 2']: 'ESH_max_output' is a required property"""
        )

    def test_any_of_conditions(self):
        # Lighting must have at least one of `led` or `incandescent`
        self.project_dict["Zone"]["zone 1"]["Lighting"]["bulbs"] = {"wrong": {}}
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['Zone', 'zone 1', 'Lighting', 'bulbs']: {'wrong': {}} is not valid under any of the given schemas"""
        )

    def test_nested_conditions(self):
        # SpaceHeatSystem->type=WetDistribution->emitters->wet_emitter_type=radiator
        # has different required properties to
        # `SpaceHeatSystem->type=WetDistribution->emitters->wet_emitter_type=ufh
        # Radiator wet emitter expects `n` as a property
        self.project_dict["SpaceHeatSystem"]["main 1"] = {
            "type": "WetDistribution",
            "temp_diff_emit_dsgn": 12,
            "variable_flow": True,
            "HeatSource": {"name": "something"},
            "ecodesign_controller": {"ecodesign_control_class": 1},
            "design_flow_temp": 20,
            "Zone": "zone 1",
            "min_flow_rate": 12,
            "max_flow_rate": 12,
            "thermal_mass": 12,
            "emitters": [{"wet_emitter_type": "radiator", "frac_convective": 12, "c": 1}],
        }
        # Whereas ufh emitter expects `emitter_floor_area` as a property
        self.project_dict["SpaceHeatSystem"]["main 2"] = {
            "type": "WetDistribution",
            "temp_diff_emit_dsgn": 12,
            "variable_flow": True,
            "HeatSource": {"name": "something"},
            "ecodesign_controller": {"ecodesign_control_class": 1},
            "design_flow_temp": 20,
            "Zone": "zone 1",
            "min_flow_rate": 12,
            "max_flow_rate": 12,
            "thermal_mass": 12,
            "emitters": [
                {
                    "wet_emitter_type": "ufh",
                    "frac_convective": 12,
                    "equivalent_specific_thermal_mass": 12,
                    "system_performance_factor": 12,
                }
            ],
        }
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['SpaceHeatSystem', 'main 1', 'emitters', 0]: 'n' is a required property
['SpaceHeatSystem', 'main 2', 'emitters', 0]: 'emitter_floor_area' is a required property"""
        )

    def test_conditions_apply_to_multiple_values(self):
        # MechanicalVents must always have:
        self.project_dict["InfiltrationVentilation"]["MechanicalVentilation"] = {
            "vent1": {
                "sup_air_flw_ctrl": "ODA",
                "sup_air_temp_ctrl": "NO_CTRL",
                "EnergySupply": "mains elec",
                "design_outdoor_air_flow_rate": 1,
            },
            "vent2": {
                "sup_air_flw_ctrl": "ODA",
                "sup_air_temp_ctrl": "NO_CTRL",
                "EnergySupply": "mains elec",
                "design_outdoor_air_flow_rate": 1,
            },
        }
        # Centralised continuous MEV and MVHR must have
        # measured_fan_power and measured_air_flow_rate
        # This stacks with MVHR individual requirements of mvhr_eff, mvhr_location, ductwork
        self.project_dict["InfiltrationVentilation"]["MechanicalVentilation"]["vent1"] |= {
            "vent_type": "MVHR",
            "mvhr_eff": 1,
            "mvhr_location": "inside",
            "measured_air_flow_rate": 1,
        }
        # whereas Decentralised continuous MEV and Intermittent MEV
        # must provide SFP directly
        self.project_dict["InfiltrationVentilation"]["MechanicalVentilation"]["vent2"] |= {
            "vent_type": "Intermittent MEV"
        }
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['InfiltrationVentilation', 'MechanicalVentilation', 'vent1']: 'ductwork' is a required property
['InfiltrationVentilation', 'MechanicalVentilation', 'vent1']: 'measured_fan_power' is a required property
['InfiltrationVentilation', 'MechanicalVentilation', 'vent2']: 'SFP' is a required property"""
        )

    def test_conditions_apply_to_non_required_properties(self):
        # Given a SpaceHeatSystem of type WetDistribution, it always needs:
        wet_distribution_baseline = {
            "type": "WetDistribution",
            "emitters": [],
            "temp_diff_emit_dsgn": 1,
            "HeatSource": {"name": "hp"},
            "ecodesign_controller": {"ecodesign_control_class": 1},
            "design_flow_temp": 20,
            "Zone": "zone1",
        }
        self.project_dict["SpaceHeatSystem"]["main 1"] = deepcopy(wet_distribution_baseline)
        self.project_dict["SpaceHeatSystem"]["main 2"] = deepcopy(wet_distribution_baseline)
        self.project_dict["SpaceHeatSystem"]["main 3"] = deepcopy(wet_distribution_baseline)
        # When variable flow is present and true
        # then min_flow_rate, max_flow_rate are required
        self.project_dict["SpaceHeatSystem"]["main 1"] |= {"variable_flow": True}
        # When variable flow is present and false, or when not present
        # then design_flow_rate is required
        self.project_dict["SpaceHeatSystem"]["main 2"] |= {"variable_flow": False}
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['SpaceHeatSystem', 'main 1']: 'min_flow_rate' is a required property
['SpaceHeatSystem', 'main 1']: 'max_flow_rate' is a required property
['SpaceHeatSystem', 'main 2']: 'design_flow_rate' is a required property
['SpaceHeatSystem', 'main 3']: 'design_flow_rate' is a required property"""
        )

    def test_value_out_of_range_raises(self):
        self.project_dict["NumberOfBedrooms"] = -1
        with self.assertRaises(ValueError) as error_context:
            apply_schema_validation(self.project_dict)
        assert (
            str(error_context.exception)
            == """FHS input validation failed:
['NumberOfBedrooms']: -1 is less than the minimum of 0"""
        )
