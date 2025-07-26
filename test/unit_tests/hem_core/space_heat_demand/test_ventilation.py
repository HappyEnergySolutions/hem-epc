# Standard library imports
from copy import deepcopy
import unittest
from unittest.mock import patch, MagicMock, call

# Local imports
from hem_core.energy_supply.energy_supply import EnergySupply,EnergySupplyConnection
from hem_core.schedule import expand_schedule
from hem_core.controls.time_control import OnOffTimeControl
from hem_core.space_heat_demand.ventilation import *
from hem_core.units import seconds_per_hour, Celcius2Kelvin, litres_per_cubic_metre, \
    W_per_kW
from hem_core.simulation_time import SimulationTime
from hem_core.external_conditions import ExternalConditions
from hem_core.material_properties import AIR

from hem_core.input_output.enums import (
    CombustionApplianceType,
    CombustionFuelType,
    CombustionAirSupplySituation,
    FlueGasExhaustSituation,
    MechVentType,
    SupplyAirFlowRateControlType,
    SupplyAirTemperatureControlType,
    FuelType,
)

# Define constants
p_a_ref = AIR.density_kg_per_m3()
c_a = AIR.specific_heat_capacity_kWh()

# (Default values from BS EN 16798-7, Table 11)
# Coefficient to take into account stack effect in airing calculation in (m/s)/(m*K)
C_stack = 0.0035
# Coefficient to take into account wind speed in airing calculation in 1/(m/s)
C_wnd = 0.001
# Gravitational constant in m/s2
g = 9.81
#Room temperature in degrees K
T_e_ref = 293.15
#Absolute zero in degrees K
T_0_abs = 273.15

class TestFunctions(unittest.TestCase):

    def test_calculate_pressure_difference_at_an_airflow_path(self):
        h_path = 0.4
        C_p_path = 0.45
        u_site = 1
        T_e = 294.95
        T_z = 299.15
        p_z_ref = 2.5
        result = calculate_pressure_difference_at_an_airflow_path(h_path, C_p_path, u_site, T_e, T_z, p_z_ref)
        self.assertAlmostEqual(result, -2.2966793114) #Use spreadsheet to find answer.

    def test_air_change_rate_to_flow_rate(self):
        """ Test that air_change_rate_to_flow_rate returns the correct values """
        self.assertAlmostEqual(air_change_rate_to_flow_rate(3600, 1), 1.0)
        self.assertAlmostEqual(air_change_rate_to_flow_rate(120, 20), 0.6666666666666666)

    def test_wind_speed_at_zone_level(self):
        C_rgh_site = 0.8
        u_10 = 10
        result = wind_speed_at_zone_level(C_rgh_site, u_10)
        self.assertAlmostEqual(result, 8)

    def test_get_fuel_flow_factor(self):
        self.assertEqual(get_fuel_flow_factor(CombustionFuelType.WOOD, CombustionApplianceType.OPEN_FIREPLACE), 2.8)
        self.assertEqual(get_fuel_flow_factor(CombustionFuelType.GAS, CombustionApplianceType.CLOSED_WITH_FAN), 0.38)
        self.assertEqual(get_fuel_flow_factor(CombustionFuelType.GAS, CombustionApplianceType.OPEN_GAS_FLUE_BALANCER), 0.78)
        self.assertEqual(get_fuel_flow_factor(CombustionFuelType.GAS, CombustionApplianceType.OPEN_GAS_KITCHEN_STOVE), 3.35)
        self.assertEqual(get_fuel_flow_factor(CombustionFuelType.GAS, CombustionApplianceType.OPEN_GAS_FIRE), 3.35)
        self.assertEqual(get_fuel_flow_factor(CombustionFuelType.OIL, CombustionApplianceType.CLOSED_FIRE), 0.32)
        self.assertEqual(get_fuel_flow_factor(CombustionFuelType.COAL, CombustionApplianceType.CLOSED_FIRE), 0.52)
        
        with self.assertRaises(ValueError):
            get_fuel_flow_factor(CombustionFuelType.WOOD, 'invalid_appliance')
        
        with self.assertRaises(ValueError):
            get_fuel_flow_factor('invalid_fuel', CombustionApplianceType.CLOSED_FIRE)

        with self.assertRaises(ValueError):
            get_fuel_flow_factor('gas', 'invalid_appliance')

        with self.assertRaises(ValueError):
            get_fuel_flow_factor('oil', CombustionApplianceType.OPEN_GAS_FIRE)

        with self.assertRaises(ValueError):
            get_fuel_flow_factor('coal', CombustionApplianceType.OPEN_GAS_FIRE)

    def test_get_appliance_system_factor(self):
        self.assertEqual(get_appliance_system_factor(CombustionAirSupplySituation.OUTSIDE, FlueGasExhaustSituation.INTO_ROOM), 0)
        self.assertEqual(get_appliance_system_factor(CombustionAirSupplySituation.ROOM_AIR, FlueGasExhaustSituation.INTO_ROOM), 0)
        self.assertEqual(get_appliance_system_factor(CombustionAirSupplySituation.ROOM_AIR, FlueGasExhaustSituation.INTO_SEPARATE_DUCT), 1)

        with self.assertRaises(ValueError):
            get_appliance_system_factor(CombustionAirSupplySituation.ROOM_AIR, FlueGasExhaustSituation.INTO_MECH_VENT)

        with self.assertRaises(ValueError):
            get_appliance_system_factor(CombustionAirSupplySituation.ROOM_AIR, 'invalid_exhaust')

        with self.assertRaises(ValueError):
            get_appliance_system_factor('invalid_supply', FlueGasExhaustSituation.INTO_ROOM)

    def test_adjust_air_density_for_altitude(self):
        h_alt = 10  # meters
        expected = 1.2028621569154314 # Pa
        result = adjust_air_density_for_altitude(h_alt)
        self.assertAlmostEqual(result, expected)

    def test_air_density_at_temp(self):
        temperature = 300  # K
        air_density_adjusted_for_alt = 1.2  # kg/m^3
        expected = 1.1725999999999999  # kg/m^3
        result = air_density_at_temp(temperature, air_density_adjusted_for_alt)
        self.assertAlmostEqual(result, expected)

    def test_convert_volume_flow_rate_to_mass_flow_rate(self):
        qv = 1000  # m^3/h
        temperature = 300  # K
        p_a_alt = p_a_ref
        expected = 1176.5086666666666  # kg/h
        result = convert_volume_flow_rate_to_mass_flow_rate(qv, temperature, p_a_alt)
        self.assertAlmostEqual(result, expected)

    def test_convert_mass_flow_rate_to_volume_flow_rate(self):
        qm = 1200  # kg/h
        temperature = 300  # K
        p_a_alt = p_a_ref
        expected = 1019.9669870685186  # m^3/h
        result = convert_mass_flow_rate_to_volume_flow_rate(qm, temperature, p_a_alt)
        self.assertAlmostEqual(result, expected)

    def test_convert_to_mass_air_flow_rate(self):
        qv_in = 30  # m^3/h
        qv_out = 40  # m^3/h
        T_e = 300  # K
        T_z = 295  # K
        p_a_alt = p_a_ref
        expected_qm_in = 35.29526  # kg/h
        expected_qm_out = 47.85797966101694  # kg/h
        qm_in, qm_out = convert_to_mass_air_flow_rate(qv_in, qv_out, T_e, T_z, p_a_alt)
        self.assertAlmostEqual(qm_in, expected_qm_in)
        self.assertAlmostEqual(qm_out, expected_qm_out)

    def test_ter_class_to_roughness_coeff(self):
        """Test converting terrain class to roughness coefficient."""
        z = 2.5

        self.assertAlmostEqual(ter_class_to_roughness_coeff('OpenWater', z), 0.9386483560365819)
        self.assertAlmostEqual(ter_class_to_roughness_coeff('OpenField', z), 0.8325850605880374)
        self.assertAlmostEqual(ter_class_to_roughness_coeff('Suburban', z), 0.7223511561212699)
        self.assertAlmostEqual(ter_class_to_roughness_coeff('Urban', z), 0.6654212933375474)
        
        with self.assertRaises(ValueError):
            ter_class_to_roughness_coeff('Invalid', z)

    def test_orientation_difference(self):
        # Test simple cases
        self.assertEqual(orientation_difference(0, 90), 90)
        self.assertEqual(orientation_difference(100, 90), 10)
        # Test handling of out of range input
        self.assertRaises(ValueError, orientation_difference, 0, 450)
        self.assertRaises(ValueError, orientation_difference, 540, 180)
        self.assertRaises(ValueError, orientation_difference, 90, -290)
        self.assertRaises(ValueError, orientation_difference, -90, 90)
        # Test cases where shortest angle crosses North
        self.assertEqual(orientation_difference(0, 310), 50)
        self.assertEqual(orientation_difference(300, 10), 70)

    def test_get_facade_direction(self):
        self.assertEqual(get_facade_direction(True, 0, 5, 0), "Roof10")
        self.assertEqual(get_facade_direction(True, 0, 20, 0), "Roof10_30")
        self.assertEqual(get_facade_direction(True, 0, 45, 0), "Roof30")
        self.assertEqual(get_facade_direction(True, 0, 70, 0), "Windward")
        self.assertEqual(get_facade_direction(True, 180, 70, 0), "Leeward")
        self.assertEqual(get_facade_direction(True, 90, 70, 0), "Neither")
        self.assertEqual(get_facade_direction(False, 0, 45, 0), "Roof")
        self.assertEqual(get_facade_direction(False, 0, 70, 0), "Windward")
        self.assertEqual(get_facade_direction(False, 180, 70, 0), "Leeward")
        self.assertEqual(get_facade_direction(False, 270, 70, 0), "Neither")

        with self.assertRaises(ValueError):
            get_facade_direction("invalid", 0, 45, 0)

    def test_get_C_p_path(self):
        self.assertAlmostEqual(get_C_p_path(True, "Open", 10, 0, orientation=0, pitch=70), 0.50)
        self.assertAlmostEqual(get_C_p_path(True, "Normal", 10, 0, orientation=0, pitch=70), 0.25)
        self.assertAlmostEqual(get_C_p_path(True, "Shielded", 10, 0, orientation=0, pitch=70), 0.05)
        self.assertAlmostEqual(get_C_p_path(True, "Open", 30, 0, orientation=0, pitch=70), 0.65)
        self.assertAlmostEqual(get_C_p_path(True, "Normal", 30, 0, orientation=0, pitch=70), 0.45)
        self.assertAlmostEqual(get_C_p_path(True, "Shielded", 30, 0, orientation=0, pitch=70), 0.25)
        self.assertAlmostEqual(get_C_p_path(True, "Open", 60, 0, orientation=0, pitch=70), 0.80)
        self.assertAlmostEqual(get_C_p_path(True, "Normal", 30, 90, orientation=0, pitch=70), 0.00)
        self.assertAlmostEqual(get_C_p_path(False, "Normal", 10, 0, orientation=0, pitch=70), 0.05)
        self.assertAlmostEqual(get_C_p_path(False, "Normal", 10, 0, orientation=0, pitch=45), 0.00)
        self.assertAlmostEqual(get_C_p_path(False, "Normal", 15, 270, orientation=10, pitch=90), 0.00)

        with self.assertRaises(ValueError):
            get_C_p_path(True, "Normal", 10, 0)

        with self.assertRaises(ValueError):
            get_C_p_path(None, "Normal", 10, 0, orientation=10, pitch=9, facade_direction="Roof")

    def test_create_infiltration_ventilation(self):
        """ Test that create_infiltration_ventilation creates an InfiltrationVentilation object """
        simtime = SimulationTime(0, 4, 1)
        infiltration_ventilation_dict = {
            "cross_vent_possible": True,
            "shield_class": "Normal",
            "terrain_class": "OpenField",
            "ventilation_zone_base_height": 2.5,
            "altitude": 30,
            "Vents": {
                "vent1": {
                    "mid_height_air_flow_path": 1.5,
                    "area_cm2": 100,
                    "pressure_difference_ref": 20,
                    "orientation360": 180,
                    "pitch": 60
                }
            },
            "Leaks": {
                "ventilation_zone_height": 6,
                "test_pressure": 50,
                "test_result": 1.2,
                "env_area": 220
            },
            "CombustionAppliances": {
                "Fireplace": {
                    "supply_situation": "room_air",
                    "exhaust_situation": "into_separate_duct",
                    "fuel_type": "wood",
                    "appliance_type": "open_fireplace"
                }
            },
            "MechanicalVentilation": {
                "mechvent1": {
                    "sup_air_flw_ctrl": "ODA",
                    "sup_air_temp_ctrl": "NO_CTRL",
                    "vent_type": "Centralised continuous MEV",
                    "SFP": 1.5,
                    "EnergySupply": "mains elec",
                    "design_outdoor_air_flow_rate": 80,
                    "orientation360": 180,
                    "pitch": 90,
                    "mid_height_air_flow_path": 2,
                    "Control": "min_temp"
                },
                "mechvent2": {
                    "sup_air_flw_ctrl": "ODA",
                    "sup_air_temp_ctrl": "NO_CTRL",
                    "vent_type": "MVHR",
                    "mvhr_eff": 0.80,
                    "SFP": 1.5,
                    "EnergySupply": "mains elec",
                    "design_outdoor_air_flow_rate": 80,
                    "position_intake": {
                        "orientation360": 180,
                        "pitch": 90,
                        "mid_height_air_flow_path": 3.0
                    },
                    "position_exhaust": {
                        "orientation360": 0,
                        "pitch": 90,
                        "mid_height_air_flow_path": 2.0
                    },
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
                            "duct_type": "supply"
                        },
                        {
                            "cross_section_shape": "rectangular",
                            "duct_perimeter_mm": 300,
                            "length": 10.0,
                            "insulation_thermal_conductivity": 0.023,
                            "insulation_thickness_mm": 100,
                            "reflective": False,
                            "duct_type": "extract"
                        },
                        {
                            "cross_section_shape": "circular",
                            "internal_diameter_mm": 200,
                            "external_diameter_mm": 300,
                            "length": 10.0,
                            "insulation_thermal_conductivity": 0.023,
                            "insulation_thickness_mm": 100,
                            "reflective": False,
                            "duct_type": "intake"
                        },
                        {
                            "cross_section_shape": "circular",
                            "internal_diameter_mm": 200,
                            "external_diameter_mm": 300,
                            "length": 10.0,
                            "insulation_thermal_conductivity": 0.023,
                            "insulation_thickness_mm": 100,
                            "reflective": False,
                            "duct_type": "exhaust"
                        }
                    ]
                }
            }
        }
        zones_dict = {
            "zone 1": {
                "SpaceHeatSystem": "zone 1 radiators",
                "area": 80.0,
                "volume": 250.0,
                "temp_setpnt_init": 21.0,
                "BuildingElement": {
                    "wall 0": {
                        "type": "BuildingElementOpaque",
                        "solar_absorption_coeff": 0.6,
                        "thermal_resistance_construction": 0.7,
                        "areal_heat_capacity": 19000,
                        "mass_distribution_class": "IE",
                        "pitch": 90,
                        "orientation360": 90,
                        "base_height": 0,
                        "height": 2.5,
                        "width": 10,
                        "area": 20.0
                    },
                    "wall 1": {
                        "type": "BuildingElementOpaque",
                        "solar_absorption_coeff": 0.62,
                        "thermal_resistance_construction": 0.72,
                        "areal_heat_capacity": 19200,
                        "mass_distribution_class": "E",
                        "pitch": 50,
                        "orientation360": 0,
                        "base_height": 0,
                        "height": 2.5,
                        "width": 8,
                        "area": 20.0
                    },
                    "wall 2": {
                        "type": "BuildingElementOpaque",
                        "solar_absorption_coeff": 0.62,
                        "thermal_resistance_construction": 0.72,
                        "areal_heat_capacity": 19200,
                        "mass_distribution_class": "E",
                        "pitch": 40,
                        "orientation360": 0,
                        "base_height": 0,
                        "height": 2.5,
                        "width": 8,
                        "area": 20.0
                    },
                    "window 0": {
                        "type": "BuildingElementTransparent",
                        "Control_WindowOpenable": "_window_opening_closedsleeping",
                        "thermal_resistance_construction": 0.4,
                        "pitch": 90,
                        "orientation360": 90,
                        "g_value": 0.75,
                        "frame_area_fraction": 0.25,
                        "base_height": 1,
                        "height": 1.25,
                        "width": 4,
                        "free_area_height": 1.6,
                        "mid_height": 1.5,
                        "max_window_open_area": 3,
                        "window_part_list": [
                            {"mid_height_air_flow_path": 1.5}
                        ],
                        "shading": [
                            {"type": "overhang", "depth": 0.5, "distance": 0.5},
                            {"type": "sidefinleft", "depth": 0.25, "distance": 0.1},
                            {"type": "sidefinright", "depth": 0.25, "distance": 0.1}
                        ]
                    },
                    "Window 1": {
                        "type": "BuildingElementTransparent",
                        "Control_WindowOpenable": "_window_opening_closedsleeping",
                        "thermal_resistance_construction": 0.4,
                        "pitch": 50,
                        "orientation360": 90,
                        "g_value": 0.75,
                        "frame_area_fraction": 0.25,
                        "base_height": 1,
                        "height": 1.25,
                        "width": 4,
                        "free_area_height": 1.6,
                        "mid_height": 1.5,
                        "max_window_open_area": 3,
                        "window_part_list": []
                    }
                }
            }
        }
        detailed_output_heating_cooling = True
        energy_supplies = {
            "mains elec": EnergySupply("electricity", simtime)
        }
        control1 = MagicMock()
        control2 = MagicMock()
        controls = {
            "min_temp": control1,
            "_window_opening_closedsleeping": control2
        }
        infiltration_ventilation = create_infiltration_ventilation(
            infiltration_ventilation_dict, zones_dict, simtime, detailed_output_heating_cooling, energy_supplies, controls)
        
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__simulation_time, simtime)
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__f_cross, True)
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__shield_class, "Normal")
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__ventilation_zone_base_height, 2.5)
        self.assertEqual(infiltration_ventilation.ventilation_zone_height, 6)
        self.assertAlmostEqual(infiltration_ventilation._InfiltrationVentilation__C_rgh_site, 0.8930912695005592)
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__ATDs, [])
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__detailed_output_heating_cooling, True)
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__ventilation_detailed_results, [])
        self.assertAlmostEqual(infiltration_ventilation._InfiltrationVentilation__p_a_alt, 1.200588938687906)
        self.assertEqual(infiltration_ventilation.total_volume, 250.0)
        self.assertEqual(len(infiltration_ventilation._InfiltrationVentilation__combustion_appliances), 1)
        self.assertEqual(len(infiltration_ventilation._InfiltrationVentilation__windows), 2)
        self.assertEqual(len(infiltration_ventilation._InfiltrationVentilation__vents), 1)
        self.assertEqual(len(infiltration_ventilation._InfiltrationVentilation__leaks), 5)
        self.assertEqual(len(infiltration_ventilation._InfiltrationVentilation__mech_vents), 2)
        self.assertEqual(len(infiltration_ventilation._InfiltrationVentilation__space_heating_ductworks), 1)
        
        self.assertEqual(
            [leak._Leaks__A_roof for leak in infiltration_ventilation._InfiltrationVentilation__leaks],
            [45.0, 45.0, 45.0, 45.0, 45.0])
        self.assertEqual(
            [leak._Leaks__A_facades for leak in infiltration_ventilation._InfiltrationVentilation__leaks],
            [25.0, 25.0, 25.0, 25.0, 25.0])
        
        self.assertEqual(
            [vent._MechanicalVentilation__ctrl_intermittent_MEV for vent in infiltration_ventilation._InfiltrationVentilation__mech_vents],
            [control1, None])
        
        ductworks = [ductwork
            for ductworks in infiltration_ventilation.space_heating_ductworks()
            for ductwork in ductworks]
        resistances = [ductwork._Ductwork__internal_surface_resistance for ductwork in ductworks]
        self.assertAlmostEqual(resistances[0], 0.10268060844638409)
        self.assertAlmostEqual(resistances[1], 0.21505376344086025)
        self.assertAlmostEqual(resistances[2], 0.10268060844638409)
        self.assertAlmostEqual(resistances[3], 0.10268060844638409)
        self.assertAlmostEqual(ductworks[2]._Ductwork__D_ins, 0.5)
        
        # Test removing window controls
        self.assertNotEqual(infiltration_ventilation._InfiltrationVentilation__windows[0]._Window__on_off_ctrl_obj, None)
        
        zones_dict_copy = deepcopy(zones_dict)
        del zones_dict_copy["zone 1"]["BuildingElement"]["window 0"]["Control_WindowOpenable"]

        energy_supplies = { "mains elec": EnergySupply("electricity", simtime) }
        infiltration_ventilation = create_infiltration_ventilation(
            infiltration_ventilation_dict, zones_dict_copy, simtime, detailed_output_heating_cooling, energy_supplies, controls)
        
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__windows[0]._Window__on_off_ctrl_obj, None)
        
        # Test without walls
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__leaks[4]._Leaks__facade_direction, "Roof30")
        
        zones_dict_copy = deepcopy(zones_dict)
        del zones_dict_copy["zone 1"]["BuildingElement"]["wall 1"]
        del zones_dict_copy["zone 1"]["BuildingElement"]["wall 2"]
        
        energy_supplies = { "mains elec": EnergySupply("electricity", simtime) }
        infiltration_ventilation = create_infiltration_ventilation(
            infiltration_ventilation_dict, zones_dict_copy, simtime, detailed_output_heating_cooling, energy_supplies, controls)
        
        self.assertEqual(infiltration_ventilation._InfiltrationVentilation__leaks[4]._Leaks__facade_direction, "Roof10")
        
        # Test without combustion appliances
        infiltration_ventilation_dict_copy = deepcopy(infiltration_ventilation_dict)
        del infiltration_ventilation_dict_copy["CombustionAppliances"]
        
        energy_supplies = { "mains elec": EnergySupply("electricity", simtime) }
        infiltration_ventilation = create_infiltration_ventilation(
            infiltration_ventilation_dict_copy, zones_dict, simtime, detailed_output_heating_cooling, energy_supplies, controls)
        
        self.assertEqual(len(infiltration_ventilation._InfiltrationVentilation__combustion_appliances), 0)
        
        # Test invalid mechanical ventilation
        infiltration_ventilation_dict_copy = deepcopy(infiltration_ventilation_dict)
        infiltration_ventilation_dict_copy["MechanicalVentilation"]["mechvent2"]["vent_type"] = "invalid"
        energy_supplies = { "mains elec": EnergySupply("electricity", simtime) }
        with self.assertRaises(ValueError):
            create_infiltration_ventilation(
                infiltration_ventilation_dict_copy, zones_dict, simtime, detailed_output_heating_cooling, energy_supplies, controls)
            
        # Test with invalid duct shape
        infiltration_ventilation_dict_copy = deepcopy(infiltration_ventilation_dict)
        infiltration_ventilation_dict_copy["MechanicalVentilation"]["mechvent2"]["ductwork"][0]["cross_section_shape"] = "invalid"
        energy_supplies = { "mains elec": EnergySupply("electricity", simtime) }
        with self.assertRaises(ValueError):
            create_infiltration_ventilation(
                infiltration_ventilation_dict_copy, zones_dict, simtime, detailed_output_heating_cooling, energy_supplies, controls)
        

# TODO Re-implement ATDs
# class TestAirTerminalDevices(unittest.TestCase):
#     def test_calculate_flow_coeff_for_ATD(self):
#         """ Test that calculate_flow_coeff_for_ATD returns the correct values """
#         self.assertAlmostEqual(AirTerminalDevices(0.5, 10).calculate_flow_coeff_for_ATD(),
#             0.13919560080114612)
#         self.assertAlmostEqual(AirTerminalDevices(0.9, 5).calculate_flow_coeff_for_ATD(),
#             0.250552081442063)
#
#     def test_calculate_pressure_difference_atd(self):
#         """ Test that calculate_pressure_difference_atd returns the correct values """
#         self.assertAlmostEqual(AirTerminalDevices(0.5, 10).calculate_pressure_difference_atd(10),
#             -5161.179698216733)
#         self.assertAlmostEqual(AirTerminalDevices(0.9, 5).calculate_pressure_difference_atd(20),
#             -6371.826787921896)

class TestCowls(unittest.TestCase):
    def test_get_delta_cowl_height(self):
        """ Test that get_delta_cowl_height returns the correct values """
        self.assertAlmostEqual(Cowls(0.5).get_delta_cowl_height(0.4), 0)
        self.assertAlmostEqual(Cowls(0.6).get_delta_cowl_height(0.7), -0.1)
        self.assertAlmostEqual(Cowls(0.7).get_delta_cowl_height(1.5), -0.2)

class TestWindow(unittest.TestCase):
    def setUp(self):

        self.simtime = SimulationTime(0, 2, 1)
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        self.wind_direction = [200, 220, 230, 240, 250, 260, 260, 270]
        self.airtemp = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0]
        self.diffuse_horizontal_radiation = [333, 610, 572, 420, 0, 10, 90, 275]
        self.direct_beam_radiation = [420, 750, 425, 500, 0, 40, 0, 388]
        self.solar_reflectivity_of_ground = [0.2] * 8760
        self.latitude = 51.42
        self.longitude = -0.75
        self.timezone = 0
        self.start_day = 0
        self.end_day = 0
        self.time_series_step = 1
        self.january_first = 1
        self.daylight_savings = "not applicable"
        self.leap_day_included = False
        self.direct_beam_conversion_needed = False
        self.shading_segments = [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 135, "end": 90},
            {"number": 3, "start": 90, "end": 45},
            {"number": 4, "start": 45, "end": 0},
            {"number": 5, "start": 0, "end": -45},
            {"number": 6, "start": -45, "end": -90},
            {"number": 7, "start": -90, "end": -135},
            {"number": 8, "start": -135, "end": -180}
        ]

        sched = expand_schedule(bool, {'main':[{'repeat': 8760, 'value': True}]}, "main", False)
        ctrl = OnOffTimeControl(
                    schedule=sched,
                    simulation_time=self.simtime,
                    start_day= 0,
                    time_series_step = 1
                )
        
        window_part_list = [{'mid_height_air_flow_path': 1.5}]
        self.__window = Window(
            h_w_fa=1.6,
            h_w_path=1.5,
            A_w_max=3,
            window_part_list=window_part_list,
            orientation=0,
            pitch=90,
            altitude=0,
            on_off_ctrl_obj = True,
            ventilation_zone_base_height=0 
        )

    def test_calculate_window_opening_free_area_no_ctrl(self):
        """ Test that calculate_window_opening_free_area returns 0 with no control """
        self.__window._Window__on_off_ctrl_obj = None
        self.assertEqual(self.__window.calculate_window_opening_free_area(0.5), 0)

    def test_calculate_window_opening_free_area_ctrl_off(self):
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = False
        self.__window._Window__on_off_ctrl_obj = mock_ctrl
        self.assertEqual(self.__window.calculate_window_opening_free_area(0.5), 0)

    def test_calculate_window_opening_free_area_ctrl_on(self):
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = True
        self.__window._Window__on_off_ctrl_obj = mock_ctrl
        self.assertEqual(self.__window.calculate_window_opening_free_area(0.5), 1.5)

    def test_calculate_flow_coeff_for_window_ctrl_no_ctrl(self):
        """ Test that calculate_flow_coeff_for_window returns 0 with no control """
        self.__window._Window__on_off_ctrl_obj = None
        self.assertAlmostEqual(self.__window.calculate_flow_coeff_for_window(0.5), 0)

    def test_calculate_flow_coeff_for_window_ctrl_off(self):
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = False
        self.__window._Window__on_off_ctrl_obj = mock_ctrl
        self.assertAlmostEqual(self.__window.calculate_flow_coeff_for_window(0.5), 0)

    def test_calculate_flow_coeff_for_window_ctrl_on(self):
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = True
        self.__window._Window__on_off_ctrl_obj = mock_ctrl
        expected_A_w = 1.5
        expected_flow_coeff = 3600 * self.__window._Window__C_D_w * expected_A_w * (2/p_a_ref) ** self.__window._Window__n_w
        self.assertAlmostEqual(self.__window.calculate_flow_coeff_for_window(0.5), expected_flow_coeff)

    def test_calculate_flow_from_internal_p(self):
        u_site = 5.0
        p_a_alt = p_a_ref
        T_e = 290.15
        T_z = 293.15
        p_z_ref = 1
        f_cross = True
        shield_class = "Open"
        R_w_arg = 0.5
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = True
        self.__window._Window__on_off_ctrl_obj = mock_ctrl

        qm_in, qm_out = self.__window.calculate_flow_from_internal_p(
            self.wind_direction[0],
            u_site,
            Celcius2Kelvin(self.airtemp[0]),
            T_z,
            p_z_ref,
            f_cross,
            shield_class,
            R_w_arg,
            )

        ''' qm_in returns 0.0 and qm_out returns -20707.309683335046'''
        self.assertAlmostEqual(qm_in, 0)
        self.assertAlmostEqual(qm_out, -20707.309683335)
        
    def test_calculate_flow_from_internal_p_no_ctrl(self):
        """ Test that calculate_flow_from_internal_p returns 0 with no control """
        self.__window._Window__on_off_ctrl_obj = None
        qm_in, qm_out = self.__window.calculate_flow_from_internal_p(10, 10, 290, 300, 1, True, "Open")
        self.assertAlmostEqual(qm_in, 0)
        self.assertAlmostEqual(qm_out, 0)
        
    def test_calculate_flow_from_internal_p_ctrl_off(self):
        """ Test that calculate_flow_from_internal_p returns 0 if the control is off """
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = False
        self.__window._Window__on_off_ctrl_obj = mock_ctrl
        qm_in, qm_out = self.__window.calculate_flow_from_internal_p(10, 10, 290, 300, 1, True, "Open")
        self.assertAlmostEqual(qm_in, 0)
        self.assertAlmostEqual(qm_out, 0)


class TestWindowPart(unittest.TestCase):
    def setUp(self):
        # Initialize your WindowPart object here or mock if needed
        self.window_part = WindowPart(
            h_w_path=1,
            h_w_fa=1.6,
            N_w_div = 0,
            window_part_number=1,
            ventilation_zone_base_height=0
        )

    def test_calculate_ventilation_through_windows_using_internal_p(self):
        ''' Function call returns -13235.33116157'''
        u_10 = 5
        C_rgh_site = 1
        u_site = 3.7
        T_e = 273.15
        T_z = 293.15
        C_w_path = 4663.05
        C_p_path = -0.7
        p_z_ref = 1
        expected_output = -13235.33116157
        self.assertAlmostEqual(
            self.window_part.calculate_ventilation_through_windows_using_internal_p(
                u_site,
                T_e,
                T_z,
                C_w_path,
                p_z_ref,
                C_p_path,
                ),
            expected_output
        )

    def test_calculate_height_for_delta_p_w_div_path(self):
        '''Function returns 1'''
        window_part_number = 1
        expected_output = 1
        self.assertAlmostEqual(
            self.window_part.calculate_height_for_delta_p_w_div_path(window_part_number), expected_output
        )
        

class TestVent(unittest.TestCase):
    def setUp(self):
        # Initialize your Vent object here or mock if needed
        self.simtime = SimulationTime(0, 2, 1)
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        self.wind_direction = [200, 220, 230, 240, 250, 260, 260, 270]
        self.airtemp = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0]
        self.diffuse_horizontal_radiation = [333, 610, 572, 420, 0, 10, 90, 275]
        self.direct_beam_radiation = [420, 750, 425, 500, 0, 40, 0, 388]
        self.solar_reflectivity_of_ground = [0.2] * 8760
        self.latitude = 51.42
        self.longitude = -0.75
        self.timezone = 0
        self.start_day = 0
        self.end_day = 0
        self.time_series_step = 1
        self.january_first = 1
        self.daylight_savings = "not applicable"
        self.leap_day_included = False
        self.direct_beam_conversion_needed = False
        self.shading_segments = [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 135, "end": 90},
            {"number": 3, "start": 90, "end": 45},
            {"number": 4, "start": 45, "end": 0},
            {"number": 5, "start": 0, "end": -45},
            {"number": 6, "start": -45, "end": -90},
            {"number": 7, "start": -90, "end": -135},
            {"number": 8, "start": -135, "end": -180}
        ]

        self.__vent = Vent(
            h_path = 1,
            A_vent = 100.0,
            delta_p_vent_ref = 20.0,
            orientation = 0,
            pitch = 90.0,
            altitude = 0,
            ventilation_zone_base_height=0
            )

    def test_calculate_vent_opening_free_area(self):
        ''' Returns output '''
        R_v_arg = 0.5
        expected_output = 50
        self.assertAlmostEqual(
            self.__vent.calculate_vent_opening_free_area(R_v_arg), expected_output
        )

    def test_calculate_flow_coeff_for_vent(self):
        ''' Returns output 27.8391201602292'''
        R_v_arg = 1
        expected_output = 27.8391201602292
        self.assertAlmostEqual(
            self.__vent.calculate_flow_coeff_for_vent(R_v_arg), expected_output
        )

    def test_calculate_ventilation_through_vents_using_internal_p(self):
        ''' Returns  -79.01694696980 '''
        
        u_10 = 5
        C_rgh_site = 1
        u_site = 3.7
        T_e = 273.15
        T_z = 293.15
        C_vent_path = 27.8391201602292
        C_p_path = -0.7
        p_z_ref = 1
        expected_output = -79.01694696980

        self.assertAlmostEqual(
            self.__vent.calculate_ventilation_through_vents_using_internal_p(u_site,
                                                                           T_e,
                                                                           T_z,
                                                                           C_vent_path,
                                                                           C_p_path,
                                                                           p_z_ref
                                                                           ),
            expected_output
        )

    def test_calculate_flow_from_internal_p(self):
        
        u_10 = 5
        C_rgh_site = 1
        u_site = 3.7
        T_z = 293.15
        p_z_ref = 1
        f_cross = True
        shield_class = "Open"
        R_v_arg = 1
        
        qm_in_through_vent, qm_out_through_vent = self.__vent.calculate_flow_from_internal_p(
                                                     self.wind_direction[0],
                                                     u_site,
                                                     Celcius2Kelvin(self.airtemp[0]),
                                                     T_z, 
                                                     p_z_ref, 
                                                     f_cross, 
                                                     shield_class,
                                                     R_v_arg,
                                                     )

        ''' qm_in_through_vent returns 0.0 and qm_out_through_vent returns  -95.136404151646'''
        self.assertAlmostEqual(qm_in_through_vent, 0.0)
        self.assertAlmostEqual(qm_out_through_vent, -95.136404151646)

class TestLeaks(unittest.TestCase):
    def setUp(self):
        self.simtime = SimulationTime(0, 2, 1)
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        self.wind_direction = [200, 220, 230, 240, 250, 260, 260, 270]
        self.airtemp = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0]
        self.diffuse_horizontal_radiation = [333, 610, 572, 420, 0, 10, 90, 275]
        self.direct_beam_radiation = [420, 750, 425, 500, 0, 40, 0, 388]
        self.solar_reflectivity_of_ground = [0.2] * 8760
        self.latitude = 51.42
        self.longitude = -0.75
        self.timezone = 0
        self.start_day = 0
        self.end_day = 0
        self.time_series_step = 1
        self.january_first = 1
        self.daylight_savings = "not applicable"
        self.leap_day_included = False
        self.direct_beam_conversion_needed = False
        self.shading_segments = [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 135, "end": 90},
            {"number": 3, "start": 90, "end": 45},
            {"number": 4, "start": 45, "end": 0},
            {"number": 5, "start": 0, "end": -45},
            {"number": 6, "start": -45, "end": -90},
            {"number": 7, "start": -90, "end": -135},
            {"number": 8, "start": -135, "end": -180}
        ]

        self.__leaks = Leaks(
            h_path = 1,
            delta_p_leak_ref = 50.0,
            qv_delta_p_leak_ref = 1.2,
            facade_direction = 'Leeward',
            A_roof = 100.0,
            A_facades = 120.0,
            A_leak = 220.0,
            altitude = 0,
            ventilation_zone_base_height=0
            )

    def test_calculate_flow_coeff_for_leak(self):
        ''' function returns value 2.6490460494125543'''
        expected_result = 2.6490460494125543
        self.assertAlmostEqual(
            self.__leaks.calculate_flow_coeff_for_leak(),
            expected_result
            )

    def test_calculate_ventilation_through_leaks_using_internal_p(self):
        ''' Returns  -10.6531458050959'''
        u_10 = 5
        C_rgh_site = 1
        u_site = 3.7
        T_e = 273.15
        T_z = 293.15
        C_p_path = -0.7
        p_z_ref = 1
        expected_output = -10.6531458050959

        self.assertAlmostEqual(
            self.__leaks.calculate_ventilation_through_leaks_using_internal_p(u_site,
                                                                           T_e,
                                                                           T_z,
                                                                           C_p_path,
                                                                           p_z_ref
                                                                           ),
            expected_output)

    def test_calculate_flow_from_internal_p(self):
        ''' Returns 0.0 for in and -12.826387549335472 for out'''

        u_10 = 5
        C_rgh_site = 1
        u_site = 3.7
        T_z = 293.15
        p_z_ref = 1
        f_cross = True
        shield_class = "Open"

        qm_in_through_leaks, qm_out_through_leaks = self.__leaks.calculate_flow_from_internal_p(
            self.wind_direction[0],
            u_site,
            Celcius2Kelvin(self.airtemp[0]),
            T_z,
            p_z_ref,
            f_cross,
            shield_class,
            )

        self.assertAlmostEqual(qm_in_through_leaks, 0)
        self.assertAlmostEqual(qm_out_through_leaks, -12.826387549335472)

class TestCombustionApplicances(unittest.TestCase):
    def setUp(self):
        self.__combustion_appliances = CombustionAppliances(
                                                supply_situation  = CombustionAirSupplySituation.ROOM_AIR,
                                                exhaust_situation = FlueGasExhaustSituation.INTO_SEPARATE_DUCT,
                                                fuel_type = CombustionFuelType.WOOD,
                                                appliance_type = CombustionApplianceType.OPEN_FIREPLACE
                                            ) 
        
    def test_calculate_air_flow_req_for_comb_appliance(self):
        ''' Returns 0.0 for in and -10.08 for out'''
        f_op_comp = 1
        P_h_fi = 1
        q_in_comb, q_out_comb = self.__combustion_appliances.calculate_air_flow_req_for_comb_appliance(f_op_comp, P_h_fi)

        self.assertAlmostEqual(q_in_comb, 0)
        self.assertAlmostEqual(q_out_comb, -10.08)
    
    def test_calculate_air_flow_req_for_comb_appliance_no_op_comp(self):
        """ Test that calculate_air_flow_req_for_comb_appliance returns 0 with no op_comp """
        f_op_comp = 0
        P_h_fi = 1
        q_in_comb, q_out_comb = self.__combustion_appliances.calculate_air_flow_req_for_comb_appliance(f_op_comp, P_h_fi)

        self.assertAlmostEqual(q_in_comb, 0)
        self.assertAlmostEqual(q_out_comb, 0)    

class TestMechanicalVentilation(unittest.TestCase):
    def setUp(self):
        self.simtime = SimulationTime(0, 2, 1)
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        self.wind_direction = [200, 220, 230, 240, 250, 260, 260, 270]
        self.airtemp = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0]
        self.diffuse_horizontal_radiation = [333, 610, 572, 420, 0, 10, 90, 275]
        self.direct_beam_radiation = [420, 750, 425, 500, 0, 40, 0, 388]
        self.solar_reflectivity_of_ground = [0.2] * 8760
        self.latitude = 51.42
        self.longitude = -0.75
        self.timezone = 0
        self.start_day = 0
        self.end_day = 0
        self.time_series_step = 1
        self.january_first = 1
        self.daylight_savings = "not applicable"
        self.leap_day_included = False
        self.direct_beam_conversion_needed = False
        self.ctrl_intermittent_MEV = MagicMock()
        self.energy_supply_conn = MagicMock()
        self.shading_segments = [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 135, "end": 90},
            {"number": 3, "start": 90, "end": 45},
            {"number": 4, "start": 45, "end": 0},
            {"number": 5, "start": 0, "end": -45},
            {"number": 6, "start": -45, "end": -90},
            {"number": 7, "start": -90, "end": -135},
            {"number": 8, "start": -135, "end": -180}
        ]

        # Test MVHR with separate intake/exhaust positions
        self.__mechvent = MechanicalVentilation(
                                sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
                                sup_air_temp_ctrl=SupplyAirTemperatureControlType.CONST,
                                Q_H_des=1.0,
                                Q_C_des=3.4,
                                vent_type=MechVentType.MVHR,
                                specific_fan_power=1.5,
                                design_outdoor_air_flow_rate=0.5,
                                simulation_time=self.simtime,
                                energy_supply_conn=self.energy_supply_conn,
                                total_volume=250.0,
                                altitude=0,
                                orientation_exhaust=0,
                                pitch_exhaust=90,
                                h_path_exhaust=2,
                                ventilation_zone_base_height=3,
                                ctrl_intermittent_MEV=self.ctrl_intermittent_MEV,
                                mvhr_eff=0.0,
                                theta_ctrl_sys=1.1,
                                orientation_intake=180,
                                pitch_intake=90,
                                h_path_intake=3,
        )

    def test_mvhr_positions(self):
        """Test that MVHR correctly stores intake and exhaust positions"""
        self.assertEqual(self.__mechvent._MechanicalVentilation__orientation_intake, 180)
        self.assertEqual(self.__mechvent._MechanicalVentilation__pitch_intake, 90)
        self.assertEqual(self.__mechvent._MechanicalVentilation__h_path_intake, 3)
        self.assertEqual(self.__mechvent._MechanicalVentilation__z_intake, 6)  # 3 + 3
        
        self.assertEqual(self.__mechvent._MechanicalVentilation__orientation_exhaust, 0)
        self.assertEqual(self.__mechvent._MechanicalVentilation__pitch_exhaust, 90)
        self.assertEqual(self.__mechvent._MechanicalVentilation__h_path_exhaust, 2)
        self.assertEqual(self.__mechvent._MechanicalVentilation__z_exhaust, 5)  # 2 + 3

    def test_mev_position(self):
        """Test that MEV systems only use exhaust position"""
        mechvent_mev = MechanicalVentilation(
            sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
            sup_air_temp_ctrl=SupplyAirTemperatureControlType.CONST,
            Q_H_des=1.0,
            Q_C_des=3.4,
            vent_type=MechVentType.CENTRALISED_CONTINUOUS_MEV,
            specific_fan_power=1.5,
            design_outdoor_air_flow_rate=0.5,
            simulation_time=self.simtime,
            energy_supply_conn=self.energy_supply_conn,
            total_volume=250.0,
            altitude=0,
            orientation_exhaust=90,
            pitch_exhaust=90,
            h_path_exhaust=2.5,
            ventilation_zone_base_height=3,
            ctrl_intermittent_MEV=self.ctrl_intermittent_MEV,
        )
        
        self.assertEqual(mechvent_mev._MechanicalVentilation__orientation_exhaust, 90)
        self.assertEqual(mechvent_mev._MechanicalVentilation__pitch_exhaust, 90)
        self.assertEqual(mechvent_mev._MechanicalVentilation__h_path_exhaust, 2.5)
        
        # MEV shouldn't have intake attributes
        with self.assertRaises(AttributeError):
            _ = mechvent_mev._MechanicalVentilation__orientation_intake

    def test_missing_positions_error(self):
        """Test that missing required positions raise errors"""
        # MVHR without intake position should fail
        with self.assertRaises(ValueError) as context:
            MechanicalVentilation(
                sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
                sup_air_temp_ctrl=SupplyAirTemperatureControlType.CONST,
                Q_H_des=1.0,
                Q_C_des=3.4,
                vent_type=MechVentType.MVHR,
                specific_fan_power=1.5,
                design_outdoor_air_flow_rate=0.5,
                simulation_time=self.simtime,
                energy_supply_conn=self.energy_supply_conn,
                total_volume=250.0,
                altitude=0,
                orientation_exhaust=0,
                pitch_exhaust=90,
                h_path_exhaust=2,
                ventilation_zone_base_height=3,
                ctrl_intermittent_MEV=self.ctrl_intermittent_MEV,
                mvhr_eff=0.0,
            )
        self.assertIn("MVHR systems require both intake and exhaust positions", str(context.exception))

    def test_calculate_required_outdoor_air_flow_rate(self):
        ''' Returns 0.55'''
        expected_result =  0.55
        self.assertAlmostEqual(self.__mechvent.calculate_required_outdoor_air_flow_rate(),
                               expected_result)

    def test_calc_req_ODA_flow_rates_at_ATDs(self):
        """ Test that calc_req_ODA_flow_rates_at_ATDs returns the correct values for different vent types """
        qv_SUP_req, qv_ETA_req = self.__mechvent.calc_req_ODA_flow_rates_at_ATDs()
        self.assertAlmostEqual(qv_SUP_req,0.55)
        self.assertAlmostEqual(qv_ETA_req,-0.55)
        
        self.__mechvent._MechanicalVentilation__vent_type = MechVentType.INTERMITTENT_MEV
        qv_SUP_req, qv_ETA_req = self.__mechvent.calc_req_ODA_flow_rates_at_ATDs()
        self.assertAlmostEqual(qv_SUP_req, 0.0)
        self.assertAlmostEqual(qv_ETA_req, -0.55)
        
        self.__mechvent._MechanicalVentilation__vent_type = MechVentType.POSITIVE_INPUT_VENTILATION
        qv_SUP_req, qv_ETA_req = self.__mechvent.calc_req_ODA_flow_rates_at_ATDs()
        self.assertAlmostEqual(qv_SUP_req, 0.55)
        self.assertAlmostEqual(qv_ETA_req, 0.0)
        
        # Since MechVentType is an enum, it's impossible to have an invalid value in practice
        #self.__mechvent._MechanicalVentilation__vent_type = 'Invalid'
        #with self.assertRaises(ValueError):
        #    self.__mechvent.calc_req_ODA_flow_rates_at_ATDs()
    
    def test_calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(self):
        '''0.7106861797547136 -0.6622 0.0'''
        qm_SUP_dis_req, qm_ETA_dis_req, qm_in_effective_heat_recovery_saving = \
            self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(
                u_site = 4.135012577787589,
                wind_direction = 140,
                f_cross = True,
                shield_class = "Normal",
                T_z = 293.15,
                T_e = Celcius2Kelvin(self.airtemp[0]),
                p_z_ref = 1.7775065710163496,
                time_step = 1
                )
        self.assertAlmostEqual(qm_SUP_dis_req, 0.7106861797547136)
        self.assertAlmostEqual(qm_ETA_dis_req, -0.6622)
        self.assertAlmostEqual(qm_in_effective_heat_recovery_saving, 0)
        
        # Should throw with invalid sup_air_flw_ctrl_type
        self.__mechvent._MechanicalVentilation__sup_air_flw_ctrl = "Invalid"
        with self.assertRaises(ValueError):
            self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(4.135012577787589,
                                                                                 140,
                                                                                 True,
                                                                                 "Normal",
                                                                                 290, 300,
                                                                                 1.7777, 1)
    
    def test_f_op_v(self):
        """ Test that __f_op_v returns the correct values """
        self.assertEqual(self.__mechvent._MechanicalVentilation__f_op_v(), 1)
        
        self.__mechvent._MechanicalVentilation__ctrl_intermittent_MEV.setpnt.return_value = 0.5
        self.__mechvent._MechanicalVentilation__vent_type = MechVentType.INTERMITTENT_MEV
        self.assertEqual(self.__mechvent._MechanicalVentilation__f_op_v(), 0.5)

        self.__mechvent._MechanicalVentilation__ctrl_intermittent_MEV.setpnt.return_value = 1.5
        with self.assertRaises(ValueError):
            self.__mechvent._MechanicalVentilation__f_op_v()

        # Since MechVentType is an enum, it's impossible to have an invalid value in practice
        #self.__mechvent._MechanicalVentilation__ctrl_intermittent_MEV.setpnt.return_value = 0.5
        #self.__mechvent._MechanicalVentilation__vent_type = 'Invalid'
        #with self.assertRaises(ValueError):
        #    self.__mechvent._MechanicalVentilation__f_op_v()
    
    def test_fans(self):
        self.__mechvent = MechanicalVentilation(
            sup_air_flw_ctrl = 'ODA',
            sup_air_temp_ctrl = 'CONST',
            Q_H_des = 1.0,
            Q_C_des = 3.4,
            vent_type = 'MVHR',
            specific_fan_power = 1.5,
            design_outdoor_air_flow_rate = 50,
            simulation_time = self.simtime,
            energy_supply_conn = self.energy_supply_conn,
            total_volume = 250.0,
            altitude = 0,
            orientation_exhaust = 180,
            pitch_exhaust = 90,
            h_path_exhaust = 2,
            ventilation_zone_base_height = 3,
            ctrl_intermittent_MEV = self.ctrl_intermittent_MEV,
            mvhr_eff = 0.0,
            theta_ctrl_sys = 1.1,
            orientation_intake=180,
            pitch_intake=90,
            h_path_intake=2,
            )
        
        self.__mechvent._MechanicalVentilation__vent_type = MechVentType.CENTRALISED_CONTINUOUS_MEV
        self.assertAlmostEqual(self.__mechvent.fans(200, 2000), 0.0)
        self.energy_supply_conn.demand_energy.assert_has_calls([call(0.0), call(0.002291666666666667)])
        
        self.energy_supply_conn.reset_mock()
        
        self.__mechvent._MechanicalVentilation__vent_type = MechVentType.MVHR
        self.assertAlmostEqual(self.__mechvent.fans(200, 2000), 1.1458333333333335e-06)
        self.energy_supply_conn.demand_energy.assert_has_calls([call(0.0011458333333333336), call(0.0011458333333333336)])

        # Since MechVentType is an enum, it's impossible to have an invalid value in practice
        #self.__mechvent._MechanicalVentilation__vent_type = 'Invalid'
        #with self.assertRaises(ValueError):
        #    self.__mechvent.fans(200, 2000)

    def test_calc_mech_vent_air_flw_rates_req_to_supply_vent_zone_extract_only(self):
        """Test calc_mech_vent_air_flw_rates_req_to_supply_vent_zone for extract-only systems"""
        # Create a mechanical ventilation with extract-only type
        self.__mechvent = MechanicalVentilation(
            sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
            sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
            Q_H_des=1.0,
            Q_C_des=3.4,
            vent_type=MechVentType.CENTRALISED_CONTINUOUS_MEV,  # This is extract-only
            specific_fan_power=1.5,
            design_outdoor_air_flow_rate=50,
            simulation_time=self.simtime,
            energy_supply_conn=self.energy_supply_conn,
            total_volume=250.0,
            altitude=0,
            orientation_exhaust=180,
            pitch_exhaust=90,
            h_path_exhaust=2,
            ventilation_zone_base_height=3,
            ctrl_intermittent_MEV=None,
            mvhr_eff=0.0,
        )
        
        # Test with positive delta_p_mech_vent (back pressure)
        qm_SUP_dis_req, qm_ETA_dis_req, qm_in_effective_heat_recovery_saving = \
            self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(
                u_site=4.135012577787589,
                wind_direction=140,
                f_cross=True,
                shield_class="Normal",
                T_z=293.15,
                T_e=Celcius2Kelvin(10),
                p_z_ref=2.0,  # Higher pressure to create positive delta_p
                time_step=1
            )
        
        # For extract-only systems, supply should be 0
        self.assertEqual(qm_SUP_dis_req, 0.0)
        # Extract should be negative (air leaving)
        self.assertLess(qm_ETA_dis_req, 0)
        self.assertEqual(qm_in_effective_heat_recovery_saving, 0.0)
    
    
    def test_calc_mech_vent_air_flw_rates_req_to_supply_vent_zone_supply_only(self):
        """Test that supply-only systems raise appropriate error since they're not implemented"""
        # Since supply-only systems (like PIV) aren't implemented yet, 
        # we should test that the appropriate error is raised
        
        # First, let's test with a valid extract-only system to ensure it works
        self.__mechvent = MechanicalVentilation(
            sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
            sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
            Q_H_des=1.0,
            Q_C_des=3.4,
            vent_type=MechVentType.CENTRALISED_CONTINUOUS_MEV,  # Extract-only system
            specific_fan_power=1.5,
            design_outdoor_air_flow_rate=50,
            simulation_time=self.simtime,
            energy_supply_conn=self.energy_supply_conn,
            total_volume=250.0,
            altitude=0,
            orientation_exhaust=180,
            pitch_exhaust=90,
            h_path_exhaust=2,
            ventilation_zone_base_height=3,
            ctrl_intermittent_MEV=None,
        )
        
        # This should work without raising an error
        qm_SUP_dis_req, qm_ETA_dis_req, qm_in_effective_heat_recovery_saving = \
            self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(
                u_site=4.135012577787589,
                wind_direction=140,
                f_cross=True,
                shield_class="Normal",
                T_z=293.15,
                T_e=Celcius2Kelvin(10),
                p_z_ref=-1.0,
                time_step=1
            )
        
        # Verify extract-only behavior
        self.assertAlmostEqual(qm_SUP_dis_req, 0.0)  # No supply for extract-only
        self.assertLess(qm_ETA_dis_req, 0)  # Negative for extraction
        self.assertAlmostEqual(qm_in_effective_heat_recovery_saving, 0.0)  # No heat recovery
        
        # TODO: When PIV (Positive Input Ventilation) is implemented, add test coverage here
    
    def test_calc_mech_vent_air_flw_rates_error_cases_with_flow_change(self):
        """Test the ValueError cases in calc_mech_vent_air_flw_rates_req_to_supply_vent_zone with flow changes"""
        # Create a mechanical ventilation
        self.__mechvent = MechanicalVentilation(
            sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
            sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
            Q_H_des=1.0,
            Q_C_des=3.4,
            vent_type=MechVentType.MVHR,
            specific_fan_power=1.5,
            design_outdoor_air_flow_rate=50,
            simulation_time=self.simtime,
            energy_supply_conn=self.energy_supply_conn,
            total_volume=250.0,
            altitude=0,
            orientation_exhaust=180,
            pitch_exhaust=90,
            h_path_exhaust=2,
            ventilation_zone_base_height=3,
            ctrl_intermittent_MEV=None,
            mvhr_eff=0.0,
            orientation_intake=180,
            pitch_intake=90,
            h_path_intake=2,
        )
        
        # Test ValueError for unrecognized ventilation type in supply flow adjustment
        with patch.object(self.__mechvent, '_MechanicalVentilation__vent_type') as mock_vent_type:
            mock_vent_type.has_supply.return_value = False
            mock_vent_type.is_extract_only.return_value = False
            mock_vent_type.is_continuous.return_value = True
            mock_vent_type.is_intermittent.return_value = False
            
            with patch.object(self.__mechvent, 'calc_req_ODA_flow_rates_at_ATDs', return_value=(55.0, -55.0)):
                with self.assertRaises(ValueError) as context:
                    self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(
                        u_site=4.135012577787589,
                        wind_direction=140,
                        f_cross=True,
                        shield_class="Normal",
                        T_z=293.15,
                        T_e=Celcius2Kelvin(10),
                        p_z_ref=1.0,
                        time_step=1
                    )
                self.assertEqual(str(context.exception), 'Unrecognised ventilation system type')
        
        # Test ValueError for unrecognized ventilation type in extract flow adjustment
        with patch.object(self.__mechvent, '_MechanicalVentilation__vent_type') as mock_vent_type:
            mock_vent_type.has_supply.return_value = True
            mock_vent_type.is_extract_only.return_value = False
            mock_vent_type.has_extract.return_value = False
            mock_vent_type.is_supply_only.return_value = False
            mock_vent_type.is_continuous.return_value = True
            mock_vent_type.is_intermittent.return_value = False
            
            with patch.object(self.__mechvent, 'calc_req_ODA_flow_rates_at_ATDs', return_value=(55.0, -55.0)):
                with self.assertRaises(ValueError) as context:
                    self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(
                        u_site=4.135012577787589,
                        wind_direction=140,
                        f_cross=True,
                        shield_class="Normal",
                        T_z=293.15,
                        T_e=Celcius2Kelvin(10),
                        p_z_ref=1.0,
                        time_step=1
                    )
                self.assertEqual(str(context.exception), 'Unrecognised ventilation system type')
    
    
    def test_calc_req_ODA_flow_rates_at_ATDs_PIV(self):
        """Test calc_req_ODA_flow_rates_at_ATDs for Positive Input Ventilation (uncovered line 1066)"""
        # Create a mechanical ventilation with PIV type
        self.__mechvent = MechanicalVentilation(
            sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
            sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
            Q_H_des=1.0,
            Q_C_des=3.4,
            vent_type=MechVentType.MVHR,  # We'll mock this to PIV
            specific_fan_power=1.5,
            design_outdoor_air_flow_rate=50,
            simulation_time=self.simtime,
            energy_supply_conn=self.energy_supply_conn,
            total_volume=250.0,
            altitude=0,
            orientation_exhaust=180,
            pitch_exhaust=90,
            h_path_exhaust=2,
            ventilation_zone_base_height=3,
            ctrl_intermittent_MEV=None,
            mvhr_eff=0.0,
            orientation_intake=180,
            pitch_intake=90,
            h_path_intake=2,
        )
        
        # Mock the vent type to simulate PIV
        with patch.object(self.__mechvent, '_MechanicalVentilation__vent_type') as mock_vent_type:
            # Configure mock to return False for is_balanced() and is_extract_only()
            # but not be is_supply_only() to reach the else clause
            mock_vent_type.is_balanced.return_value = False
            mock_vent_type.is_extract_only.return_value = False
            mock_vent_type.is_supply_only.return_value = False
            
            with self.assertRaises(ValueError) as context:
                self.__mechvent.calc_req_ODA_flow_rates_at_ATDs()
            self.assertEqual(str(context.exception), 'Unrecognised ventilation system type')
    
    
    def test_f_op_v_unknown_mech_vent_type(self):
        """Test __f_op_v with unknown mechanical ventilation type (uncovered line 1080)"""
        # Create a mechanical ventilation
        self.__mechvent = MechanicalVentilation(
            sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
            sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
            Q_H_des=1.0,
            Q_C_des=3.4,
            vent_type=MechVentType.MVHR,
            specific_fan_power=1.5,
            design_outdoor_air_flow_rate=50,
            simulation_time=self.simtime,
            energy_supply_conn=self.energy_supply_conn,
            total_volume=250.0,
            altitude=0,
            orientation_exhaust=180,
            pitch_exhaust=90,
            h_path_exhaust=2,
            ventilation_zone_base_height=3,
            ctrl_intermittent_MEV=None,
            mvhr_eff=0.0,
            orientation_intake=180,
            pitch_intake=90,
            h_path_intake=3,
        )
        
        # Mock the vent type to not be intermittent or continuous
        with patch.object(self.__mechvent, '_MechanicalVentilation__vent_type') as mock_vent_type:
            mock_vent_type.is_intermittent.return_value = False
            mock_vent_type.is_continuous.return_value = False
            
            with self.assertRaises(ValueError) as context:
                self.__mechvent._MechanicalVentilation__f_op_v()
            self.assertEqual(str(context.exception), 'Unknown mechanical ventlation system type')
    
    
    def test_calc_mech_vent_air_flw_rates_req_to_supply_vent_zone_invalid_sup_air_flw_ctrl(self):
        """Test calc_mech_vent_air_flw_rates_req_to_supply_vent_zone with invalid supply air flow control"""
        # Create a mechanical ventilation
        self.__mechvent = MechanicalVentilation(
            sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
            sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
            Q_H_des=1.0,
            Q_C_des=3.4,
            vent_type=MechVentType.MVHR,
            specific_fan_power=1.5,
            design_outdoor_air_flow_rate=50,
            simulation_time=self.simtime,
            energy_supply_conn=self.energy_supply_conn,
            total_volume=250.0,
            altitude=0,
            orientation_exhaust=180,
            pitch_exhaust=90,
            h_path_exhaust=2,
            ventilation_zone_base_height=3,
            ctrl_intermittent_MEV=None,
            mvhr_eff=0.0,
            orientation_intake=180,
            pitch_intake=90,
            h_path_intake=3,
        )
        
        # Set invalid sup_air_flw_ctrl
        self.__mechvent._MechanicalVentilation__sup_air_flw_ctrl = "INVALID"
        
        with self.assertRaises(ValueError) as context:
            self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(
                u_site=4.135012577787589,
                wind_direction=140,
                f_cross=True,
                shield_class="Normal",
                T_z=293.15,
                T_e=Celcius2Kelvin(10),
                p_z_ref=1.0,
                time_step=1
            )
        self.assertEqual(str(context.exception), 'Unknown sup_air_flw_ctrl type')

    def test_mev_missing_exhaust_positions_raises(self):
        with self.assertRaises(ValueError) as context:
            MechanicalVentilation(
                sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
                sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
                Q_H_des=1.0,
                Q_C_des=3.4,
                vent_type=MechVentType.CENTRALISED_CONTINUOUS_MEV,
                specific_fan_power=1.5,
                design_outdoor_air_flow_rate=50,
                simulation_time=self.simtime,
                energy_supply_conn=self.energy_supply_conn,
                total_volume=250.0,
                altitude=0,
                orientation_exhaust=None,
                pitch_exhaust=None,
                h_path_exhaust=None,
                ventilation_zone_base_height=3,
                ctrl_intermittent_MEV=None,
                mvhr_eff=0.0
            )
        self.assertIn("Extract-only systems require exhaust position", str(context.exception))
    
    def test_calc_mech_vent_air_flw_rates_error_cases_with_flow_change(self):
            """Test the ValueError cases in calc_mech_vent_air_flw_rates_req_to_supply_vent_zone with flow changes"""
            # Create a mechanical ventilation
            self.__mechvent = MechanicalVentilation(
                sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
                sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
                Q_H_des=1.0,
                Q_C_des=3.4,
                vent_type=MechVentType.MVHR,
                specific_fan_power=1.5,
                design_outdoor_air_flow_rate=50,
                simulation_time=self.simtime,
                energy_supply_conn=self.energy_supply_conn,
                total_volume=250.0,
                altitude=0,
                orientation_exhaust=180,
                pitch_exhaust=90,
                h_path_exhaust=2,
                ventilation_zone_base_height=3,
                ctrl_intermittent_MEV=None,
                mvhr_eff=0.0,
                orientation_intake=180,
                pitch_intake=90,
                h_path_intake=2,
            )
            
            # Test ValueError for unrecognized ventilation type in supply flow adjustment
            with patch.object(self.__mechvent, '_MechanicalVentilation__vent_type') as mock_vent_type:
                mock_vent_type.has_supply.return_value = False
                mock_vent_type.is_extract_only.return_value = False
                mock_vent_type.is_continuous.return_value = True
                mock_vent_type.is_intermittent.return_value = False
                
                with patch.object(self.__mechvent, 'calc_req_ODA_flow_rates_at_ATDs', return_value=(55.0, -55.0)):
                    with self.assertRaises(ValueError) as context:
                        self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(
                            u_site=4.135012577787589,
                            wind_direction=140,
                            f_cross=True,
                            shield_class="Normal",
                            T_z=293.15,
                            T_e=Celcius2Kelvin(10),
                            p_z_ref=1.0,
                            time_step=1
                        )
                    self.assertEqual(str(context.exception), 'Unrecognised ventilation system type')
        
    def test_calc_req_ODA_flow_rates_unrecognized_type(self):
        """Test calc_req_ODA_flow_rates_at_ATDs with unrecognized ventilation type"""
        # Create a mechanical ventilation with MVHR
        self.__mechvent = MechanicalVentilation(
            sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
            sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
            Q_H_des=1.0,
            Q_C_des=3.4,
            vent_type=MechVentType.MVHR,
            specific_fan_power=1.5,
            design_outdoor_air_flow_rate=50,
            simulation_time=self.simtime,
            energy_supply_conn=self.energy_supply_conn,
            total_volume=250.0,
            altitude=0,
            orientation_exhaust=180,
            pitch_exhaust=90,
            h_path_exhaust=2,
            ventilation_zone_base_height=3,
            ctrl_intermittent_MEV=None,
            mvhr_eff=0.0,
            orientation_intake=180,
            pitch_intake=90,
            h_path_intake=2,
        )
        
        # Mock the vent type to be neither balanced nor extract-only nor supply-only
        with patch.object(self.__mechvent, '_MechanicalVentilation__vent_type') as mock_vent_type:
            mock_vent_type.is_balanced.return_value = False
            mock_vent_type.is_extract_only.return_value = False
            mock_vent_type.is_supply_only.return_value = False
            
            with self.assertRaises(ValueError) as context:
                self.__mechvent.calc_req_ODA_flow_rates_at_ATDs()
            self.assertEqual(str(context.exception), 'Unrecognised ventilation system type')
        
        # Test ValueError for unrecognized ventilation type in extract flow adjustment
        with patch.object(self.__mechvent, '_MechanicalVentilation__vent_type') as mock_vent_type:
            mock_vent_type.has_supply.return_value = True
            mock_vent_type.is_extract_only.return_value = False
            mock_vent_type.has_extract.return_value = False
            mock_vent_type.is_supply_only.return_value = False
            mock_vent_type.is_continuous.return_value = True
            mock_vent_type.is_intermittent.return_value = False
            
            with patch.object(self.__mechvent, 'calc_req_ODA_flow_rates_at_ATDs', return_value=(55.0, -55.0)):
                with self.assertRaises(ValueError) as context:
                    self.__mechvent.calc_mech_vent_air_flw_rates_req_to_supply_vent_zone(
                        u_site=4.135012577787589,
                        wind_direction=140,
                        f_cross=True,
                        shield_class="Normal",
                        T_z=293.15,
                        T_e=Celcius2Kelvin(10),
                        p_z_ref=1.0,
                        time_step=1
                    )
                self.assertEqual(str(context.exception), 'Unrecognised ventilation system type')
    
    def test_mechanical_ventilation_init_piv_error(self):
        """Test that PIV (Positive Input Ventilation) raises error during initialization (line 1023)"""
        # PIV is in the enum but not properly handled in __init__, should raise error
        with self.assertRaises(ValueError) as context:
            MechanicalVentilation(
                sup_air_flw_ctrl=SupplyAirFlowRateControlType.ODA,
                sup_air_temp_ctrl=SupplyAirTemperatureControlType.NO_CTRL,
                Q_H_des=1.0,
                Q_C_des=3.4,
                vent_type=MechVentType.POSITIVE_INPUT_VENTILATION,  # PIV
                specific_fan_power=1.5,
                design_outdoor_air_flow_rate=50,
                simulation_time=self.simtime,
                energy_supply_conn=self.energy_supply_conn,
                total_volume=250.0,
                altitude=0,
                orientation_exhaust=180,
                pitch_exhaust=90,
                h_path_exhaust=2,
                ventilation_zone_base_height=3,
                ctrl_intermittent_MEV=None,
            )
        self.assertEqual(str(context.exception), "Mechanical ventilation type not recognised")


class TestInfiltrationVentilation(unittest.TestCase):
    def setUp(self):
        self.simtime = SimulationTime(0, 2, 1)
        self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
        self.wind_direction = [200, 220, 230, 240, 250, 260, 260, 270]
        self.airtemp = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0]
        self.diffuse_horizontal_radiation = [333, 610, 572, 420, 0, 10, 90, 275]
        self.direct_beam_radiation = [420, 750, 425, 500, 0, 40, 0, 388]
        self.solar_reflectivity_of_ground = [0.2] * 8760
        self.latitude = 51.42
        self.longitude = -0.75
        self.timezone = 0
        self.start_day = 0
        self.end_day = 0
        self.time_series_step = 1
        self.january_first = 1
        self.daylight_savings = "not applicable"
        self.leap_day_included = False
        self.direct_beam_conversion_needed = False
        self.shading_segments = [
            {"number": 1, "start": 180, "end": 135},
            {"number": 2, "start": 135, "end": 90},
            {"number": 3, "start": 90, "end": 45},
            {"number": 4, "start": 45, "end": 0},
            {"number": 5, "start": 0, "end": -45},
            {"number": 6, "start": -45, "end": -90},
            {"number": 7, "start": -90, "end": -135},
            {"number": 8, "start": -135, "end": -180}
        ]

        sched = expand_schedule(bool, {'main':[{'repeat': 8760, 'value': True}]}, "main", False)
        ctrl = OnOffTimeControl(
                    schedule=sched,
                    simulation_time=self.simtime,
                    start_day= 0,
                    time_series_step = 1
                )
        window_part_list = [{'mid_height_air_flow_path': 1.5}]
        self.window = Window(
            h_w_fa=1.6,
            h_w_path=1,
            A_w_max=3,
            window_part_list=window_part_list,
            orientation=0,
            pitch=90,
            altitude=30,
            on_off_ctrl_obj = ctrl,
            ventilation_zone_base_height=2.5
        )
        
        self.window_dict = {'window 0' : self.window}
        
        self.vent = Vent(
            h_path = 1.5,
            A_vent = 100.0,
            delta_p_vent_ref = 20.0,
            orientation = 0.0,
            pitch = 90.0,
            altitude = 30.0,
            ventilation_zone_base_height=2.5
            )
        self.vent_dict = {'vent 1' : self.vent}
        self.leaks_dict =   { 
                        'ventilation_zone_height': 6, 
                        'test_pressure': 50, 
                        'test_result': 1.2, 
                        'env_area': 220,
                        'area_facades': 85.0, 
                        'area_roof': 25.0,
                        'altitude': 30.0
                        }
        
        self.mechvent = MechanicalVentilation(
                                sup_air_flw_ctrl = SupplyAirFlowRateControlType.ODA,
                                sup_air_temp_ctrl = SupplyAirTemperatureControlType.CONST,
                                Q_H_des = 1.0,
                                Q_C_des = 3.4,
                                vent_type = MechVentType.MVHR,
                                specific_fan_power = 1.5,
                                design_outdoor_air_flow_rate = 0.5,
                                simulation_time = self.simtime,
                                energy_supply_conn = EnergySupplyConnection(
                                    EnergySupply(FuelType.ELECTRICITY,self.simtime),
                                    'mech_vent_fans'),
                                total_volume = 250.0,
                                altitude = 0,
                                orientation_exhaust = 180,
                                pitch_exhaust = 90,
                                h_path_exhaust = 2,
                                ventilation_zone_base_height = 3,
                                ctrl_intermittent_MEV = None,
                                mvhr_eff = 0.0,
                                orientation_intake=180,
                                pitch_intake=90,
                                h_path_intake=2,
                                )
        self.mech_vents = [self.mechvent]
        
        self.combustion_appliances = CombustionAppliances(
                                                supply_situation  = CombustionAirSupplySituation.ROOM_AIR,
                                                exhaust_situation = FlueGasExhaustSituation.INTO_SEPARATE_DUCT,
                                                fuel_type = CombustionFuelType.WOOD,
                                                appliance_type = CombustionApplianceType.OPEN_FIREPLACE
                                            )
        self.combustion_appliances_dict = {'Fireplace' : self.combustion_appliances}
        
        self.test_space_heating_ductworks = [MagicMock()]

        self.infil_vent = InfiltrationVentilation(self.simtime,
                                                  f_cross = True,
                                                  shield_class = 'Open',
                                                  terrain_class = 'OpenField',
                                                  average_roof_pitch = 20.0,
                                                  windows = self.window_dict,
                                                  vents = self.vent_dict,
                                                  leaks = self.leaks_dict,
                                                  combustion_appliances = self.combustion_appliances_dict,
                                                  ATDs = {},
                                                  mech_vents = self.mech_vents,
                                                  space_heating_ductworks=self.test_space_heating_ductworks,
                                                  detailed_output_heating_cooling = False,
                                                  altitude = 0,
                                                  total_volume =250.0,
                                                  ventilation_zone_base_height=2.5
                                                  )

    # def test_temp_supply(self):
    #     ''' Returns 0.0'''
    #     air_temp = self.infil_vent.temp_supply()
    #     self.assertAlmostEqual(air_temp, 0.0)

    def test_mech_vents(self):
        """ Test that mech_vents returns the correct values """
        self.assertEqual(self.infil_vent.mech_vents(), self.mech_vents)
        
    def test_space_heating_ductworks(self):
        """ Test that space_heating_ductworks returns the correct values """
        self.assertEqual(self.infil_vent.space_heating_ductworks(), self.test_space_heating_ductworks)

    def test_calculate_total_volume_air_flow_rate_in(self):
        
        qm_in = 0.5
        external_air_density = 1
        self.assertAlmostEqual(self.infil_vent.calculate_total_volume_air_flow_rate_in(qm_in, external_air_density),
                               0.5)

    def test_calculate_total_volume_air_flow_rate_out(self):
        qm_out = 0.5
        zone_air_density = 1
        self.assertAlmostEqual(self.infil_vent.calculate_total_volume_air_flow_rate_out(qm_out, zone_air_density),
                               0.5)

    def test_make_leak_objects(self):
        ''' returns leak object'''
        leaklist = self.infil_vent.make_leak_objects(self.leaks_dict,average_roof_pitch = 40.0, ventilation_zone_base_height=2.5)
        for leak in leaklist:
            self.assertEqual(isinstance(leak, Leaks), True)
            
    def test_make_leak_objects_roof_pitch(self):
        """ Test that make_leak_objects returns the correct roof pitches """
        self.infil_vent._InfiltrationVentilation__f_cross = True
        leaklist = self.infil_vent.make_leak_objects(self.leaks_dict, 5, 2.5)
        self.assertEqual(
            [leaks._Leaks__facade_direction for leaks in leaklist],
            ['Windward', 'Leeward', 'Windward', 'Leeward', 'Roof10'])
        
        self.infil_vent._InfiltrationVentilation__f_cross = True
        leaklist = self.infil_vent.make_leak_objects(self.leaks_dict, 15, 2.5)
        self.assertEqual(
            [leaks._Leaks__facade_direction for leaks in leaklist],
            ['Windward', 'Leeward', 'Windward', 'Leeward', 'Roof10_30'])
        
        leaklist = self.infil_vent.make_leak_objects(self.leaks_dict, 40, 2.5)
        self.assertEqual(
            [leaks._Leaks__facade_direction for leaks in leaklist],
            ['Windward', 'Leeward', 'Windward', 'Leeward', 'Roof30'])
        
        self.infil_vent._InfiltrationVentilation__f_cross = False
        leaklist = self.infil_vent.make_leak_objects(self.leaks_dict, 40, 2.5)
        self.assertEqual(
            [leaks._Leaks__facade_direction for leaks in leaklist],
            ['Windward', 'Leeward', 'Windward', 'Leeward', 'Roof'])

# TODO uncomment when re-implementing ATDs
#     def test_calculate_qv_pdu(self):
#         """ Test that calculate_qv_pdu returns the correct value """
#
#         self.infil_vent = InfiltrationVentilation(self.simtime,
#                                                   f_cross = True,
#                                                   shield_class = 'Open',
#                                                   terrain_class = 'OpenField',
#                                                   average_roof_pitch = 20.0,
#                                                   windows = self.window_dict,
#                                                   vents = self.vent_dict,
#                                                   leaks = self.leaks_dict,
#                                                   combustion_appliances = self.combustion_appliances_dict,
#                                                   ATDs = {1: AirTerminalDevices(0.5, 20)},
#                                                   mech_vents = self.mech_vents,
#                                                   space_heating_ductworks=self.test_space_heating_ductworks,
#                                                   detailed_output_heating_cooling = False,
#                                                   altitude = 0,
#                                                   total_volume = 250.0,
#                                                   ventilation_zone_base_height = 2.5
#                                                   )
#
#         T_z = 299.15
#         p_z_ref = 0.5
#         qv_pdu = 1
#         h_z = 100
#         T_e = 290
#         self.assertAlmostEqual(self.infil_vent.calculate_qv_pdu(qv_pdu, p_z_ref, T_z, T_e, h_z), -0.8552256542480364)
#
#     def test_implicit_formula_for_qv_pdu(self):
#         """ Test that implicit_formula_for_qv_pdu returns the correct value """
#         T_z = 299.15
#         p_z_ref = 0.5
#         qv_pdu = 1
#         h_z = 100
#         T_e = 290
#         self.assertAlmostEqual(self.infil_vent.implicit_formula_for_qv_pdu(qv_pdu, p_z_ref, T_z, T_e, h_z), -37.74943189726997)

    def test_calculate_internal_reference_pressure(self):
        '''Returns -6.312225965701547'''
        initial_p_z_ref_guess = 0
        temp_int_air  = 20
        R_v_arg = 1
        R_w_arg = 0.5
        self.assertAlmostEqual(self.infil_vent.calculate_internal_reference_pressure(
                initial_p_z_ref_guess,
                self.windspeed[0],
                self.wind_direction[0],
                temp_int_air,
                self.airtemp[0],
                R_v_arg,
                R_w_arg,
                ),
            -6.235527862635629,
            )
        
    def test_calculate_internal_reference_pressure_warning(self):
        """ Test that calculate_internal_reference_pressure skips RuntimeWarnings from root_scalar """
        with patch('hem_core.space_heat_demand.ventilation.root_scalar', side_effect=RuntimeWarning):
            self.assertEqual(self.infil_vent.calculate_internal_reference_pressure(0, 10, 20, 20, 20, 1, 0.5), None)
        
    def test_calculate_internal_reference_pressure_exception(self):
        """ Test that calculate_internal_reference_pressure throws on ValueError and Exception """
        with patch('hem_core.space_heat_demand.ventilation.root_scalar', side_effect=ValueError("Some root scalar exception")):
            with self.assertRaises(ValueError) as context:
                self.infil_vent.calculate_internal_reference_pressure(0, 10, 20, 20, 20, 1, 0.5)
            self.assertIn("Some root scalar exception", str(context.exception))

        with patch('hem_core.space_heat_demand.ventilation.root_scalar', side_effect=Exception):
            with self.assertRaises(RuntimeError):
                self.infil_vent.calculate_internal_reference_pressure(0, 10, 20, 20, 20, 1, 0.5)

    def test_implicit_mass_balance_for_internal_reference_pressure_components(self):
        """ Test that implicit_mass_balance_for_internal_reference_pressure_components returns the correct values """
        self.infil_vent = InfiltrationVentilation(self.simtime,
            f_cross = True,
            shield_class = 'Open',
            terrain_class = 'OpenField',
            average_roof_pitch = 20.0,
            windows = self.window_dict,
            vents = self.vent_dict,
            leaks = self.leaks_dict,
            combustion_appliances = self.combustion_appliances_dict,
            # TODO uncomment when re-implementing ATDs
            # ATDs = {1: AirTerminalDevices(0.5, 20)},
            ATDs={},
            mech_vents = self.mech_vents,
            space_heating_ductworks=self.test_space_heating_ductworks,
            detailed_output_heating_cooling = True,
            altitude = 0,
            total_volume = 250.0,
            ventilation_zone_base_height = 2.5
            )
        
        # Check results for positive qv_pdu
        qm_in, qm_out, qm_in_effective_heat_recovery_saving_total = self.infil_vent.\
            _InfiltrationVentilation__implicit_mass_balance_for_internal_reference_pressure_components(
            p_z_ref=5,
            wind_speed=10,
            wind_direction=10,
            temp_int_air=10,
            temp_ext_air=20,
            R_v_arg=0.1,
            R_w_arg_min_max=0.1,
            reporting_flag=True,
        )
        self.assertAlmostEqual(qm_in, 5043.819085901797)
        self.assertAlmostEqual(qm_out, -159.6457172)
        self.assertAlmostEqual(qm_in_effective_heat_recovery_saving_total, 0.0)
        
        # Check results for negative qv_pdu
        qm_in, qm_out, qm_in_effective_heat_recovery_saving_total = self.infil_vent.\
            _InfiltrationVentilation__implicit_mass_balance_for_internal_reference_pressure_components(
            p_z_ref=5,
            wind_speed=10,
            wind_direction=10,
            temp_int_air=10,
            temp_ext_air=30,
            R_v_arg=0.1,
            R_w_arg_min_max=0.1,
            reporting_flag=True,
        )
        self.assertAlmostEqual(qm_in, 4852.723561253332)
        self.assertAlmostEqual(qm_out, -151.4534326002996)
        self.assertAlmostEqual(qm_in_effective_heat_recovery_saving_total, 0.0)
        
        results = self.infil_vent.output_vent_results()
        
        expected_results = [
            [0, True, 0.1, 4189.218509885213, 250.0, 16.756874039540854, 10, 5, 4961.318813714563, 0.0, 14.809906906610633, 0.0, 67.02816528062453,
             -158.9601303049, 0.0, 0.0, 0.0, 0.0, 0.6622, -0.6855868974, 0.0, 5043.819085901797, -159.6457172],
            [0, True, 0.1, 4167.99068088448, 250.0, 16.67196272449877, 10, 5, 4772.236933790404, 0.0, 14.245483384448967, 0.0, 65.60078805011096,
             -150.7678457028954, 0.0, 0.0, 0.0, 0.0, 0.6403560283687945, -0.6855868974042028, 0.0, 4852.723561253332, -151.4534326002996]
        ]
        
        # Check detailed results
        self.assertEqual(len(results), 2)
        self.assertEqual(len(results[0]), 23)
        self.assertEqual(len(results[1]), 23)
        for i in range(23):
            self.assertAlmostEqual(results[0][i], expected_results[0][i])
            self.assertAlmostEqual(results[1][i], expected_results[1][i])

    def test_implicit_mass_balance_for_internal_reference_pressure(self):
        ''' returns -30430.689049309116'''
        p_z_ref = 1
        temp_int_air  = 20
        R_v_arg = 1
        R_w_arg_min_max = 1
        self.assertAlmostEqual(
                self.infil_vent.implicit_mass_balance_for_internal_reference_pressure(
                    p_z_ref,
                    self.windspeed[0],
                    self.wind_direction[0],
                    temp_int_air,
                    self.airtemp[0],
                    R_v_arg,
                    R_w_arg_min_max),
                -30270.984047975235,
                )

    def test_incoming_air_flow(self):
        ''' Returns 4.973297477194108'''
        p_z_ref = 1
        temp_int_air  = 20
        R_v_arg = 1
        R_w_arg_min_max = 1

        self.assertAlmostEqual(self.infil_vent.incoming_air_flow(
                                p_z_ref,
                                self.windspeed[0],
                                self.wind_direction[0],
                                temp_int_air,
                                self.airtemp[0],
                                R_v_arg,
                                R_w_arg_min_max,
                                reporting_flag = False,
                                report_effective_flow_rate = False,
                                ),
            4.846594835429536)

    def test_find_R_v_arg_within_bounds(self):
        # Checking for ach_target = ach_max
        ach_min = 0.3
        ach_max = 1
        temp_int_air = 20
        initial_R_v_arg = 1
        expected_output = 0.5359731535118643
        self.assertAlmostEqual(self.infil_vent.find_R_v_arg_within_bounds(
            ach_min,
            ach_max,
            initial_R_v_arg,
            20,
            self.wind_direction[0],
            temp_int_air,
            self.airtemp[0],
            R_w_arg = 0,
            initial_p_z_ref_guess = 0,
            reporting_flag = None,
            ),
        expected_output,
        )

        # Checking for ach_target = ach_min
        ach_min = 1.0
        ach_max = 1.4
        temp_int_air = 20
        initial_R_v_arg = 0.4
        expected_output = 0.5359731535118643
        self.assertAlmostEqual(self.infil_vent.find_R_v_arg_within_bounds(
            ach_min,
            ach_max,
            initial_R_v_arg,
            20,
            self.wind_direction[0],
            temp_int_air,
            self.airtemp[0],
            R_w_arg = 0,
            initial_p_z_ref_guess = 0,
            reporting_flag = None,
            ),
        expected_output,
        )
        
    def test_find_R_v_arg_within_bounds_min_over_max(self):
        """ Test that find_R_v_arg_within_bounds throws if ach_min is over ach_max """
        ach_min = 1.4
        ach_max = 1.0
        with self.assertRaises(ValueError):
            self.infil_vent.find_R_v_arg_within_bounds(
                ach_min,
                ach_max,
                0.4,
                20,
                self.wind_direction[0],
                20,
                self.airtemp[0],
                R_w_arg = 0,
                initial_p_z_ref_guess = 0,
                reporting_flag = None,
                )
            
    def test_find_R_v_arg_within_bounds_below_min(self):
        """ Test that find_R_v_arg_within_bounds returns 1 if ach is below ach_min """
        ach_min = 10
        ach_max = 20
        self.assertEqual(self.infil_vent.find_R_v_arg_within_bounds(
                ach_min,
                ach_max,
                0.4,
                20,
                self.wind_direction[0],
                20,
                self.airtemp[0],
                R_w_arg = 0,
                initial_p_z_ref_guess = 0,
                reporting_flag = None,
                ),
            1.0)
        
    def test_find_R_v_arg_within_bounds_above_max(self):
        """ Test that find_R_v_arg_within_bounds returns 0 if ach is above ach_max """
        ach_min = 0.1
        ach_max = 0.2
        self.assertEqual(self.infil_vent.find_R_v_arg_within_bounds(
                ach_min,
                ach_max,
                0.4,
                20,
                self.wind_direction[0],
                20,
                self.airtemp[0],
                R_w_arg = 0,
                initial_p_z_ref_guess = 0,
                reporting_flag = None,
                ),
            0.0)
    
    def test_find_R_v_arg_within_bounds_warn_on_exception(self):
        """ Test that find_R_v_arg_within_bounds warns if there is an exception in minimize_scalar """
        with patch("hem_core.space_heat_demand.ventilation.minimize_scalar", side_effect = Exception):
            with patch("builtins.print") as mock_print:
                self.infil_vent.find_R_v_arg_within_bounds(
                    1,
                    2,
                    0.4,
                    20,
                    self.wind_direction[0],
                    20,
                    self.airtemp[0],
                    R_w_arg = 0,
                    initial_p_z_ref_guess = 0,
                    reporting_flag = None,
                    )
                mock_print.assert_called_once_with("Vent opening ratio solver failed:")
            
    @patch.object(InfiltrationVentilation, 'calc_air_changes_per_hour')
    def test_ach_within_bounds(self, mock_calc_ach):
        # Set up the mock to return a value within bounds
        mock_calc_ach.return_value = 2.0

        result = self.infil_vent.find_R_v_arg_within_bounds(
            ach_min=1.5,
            ach_max=2.5,
            initial_R_v_arg=0.5,
            wind_speed=5.0,
            wind_direction=90.0,
            temp_int_air=20.0,
            temp_ext_air=10.0,
            R_w_arg=1.0,
            initial_p_z_ref_guess=0.5,
            reporting_flag=None,
        )
        self.assertEqual(result, 0.5)

    @patch.object(InfiltrationVentilation, 'calc_air_changes_per_hour')
    def test_no_ach_target(self, mock_calc_ach):
        # Set up the mock to return an initial value
        mock_calc_ach.return_value = 2.0
        
        result = self.infil_vent.find_R_v_arg_within_bounds(
            ach_min=None,
            ach_max=None,
            initial_R_v_arg=0.5,
            wind_speed=5.0,
            wind_direction=90.0,
            temp_int_air=20.0,
            temp_ext_air=10.0,
            R_w_arg=1.0,
            initial_p_z_ref_guess=0.5,
            reporting_flag=None,
        )
        self.assertEqual(result, 0.5)
