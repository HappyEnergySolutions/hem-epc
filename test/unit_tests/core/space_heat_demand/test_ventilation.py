# Standard library imports
import unittest
from unittest.mock import MagicMock

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
test_setup()

# Local imports
from core.energy_supply.energy_supply import EnergySupply
from core.space_heat_demand.ventilation import *
from core.units import seconds_per_hour, Celcius2Kelvin, litres_per_cubic_metre, \
    W_per_kW
from core.simulation_time import SimulationTime
from core.external_conditions import ExternalConditions
from core.material_properties import AIR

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

    def test_wind_speed_at_zone_level(self):
        C_rgh_site = 0.8
        u_10 = 10
        result = wind_speed_at_zone_level(C_rgh_site, u_10)
        self.assertAlmostEqual(result, 8)

    def test_get_fuel_flow_factor(self):
        self.assertEqual(get_fuel_flow_factor('wood', 'open_fireplace'), 2.8)
        self.assertEqual(get_fuel_flow_factor('gas', 'closed_with_fan'), 0.38)
        self.assertEqual(get_fuel_flow_factor('gas', 'open_gas_flue_balancer'), 0.78)
        self.assertEqual(get_fuel_flow_factor('gas', 'open_gas_kitchen_stove'), 3.35)
        self.assertEqual(get_fuel_flow_factor('gas', 'open_gas_fire'), 3.35)
        self.assertEqual(get_fuel_flow_factor('oil', 'closed_fire'), 0.32)
        self.assertEqual(get_fuel_flow_factor('coal', 'closed_fire'), 0.52)
        
        with self.assertRaises(SystemExit):
            get_fuel_flow_factor('wood', 'invalid_appliance')
        
        with self.assertRaises(SystemExit):
            get_fuel_flow_factor('invalid_fuel', 'closed_fire')

    def test_get_appliance_system_factor(self):
        self.assertEqual(get_appliance_system_factor('outside', 'into_room'), 0)
        self.assertEqual(get_appliance_system_factor('room_air', 'into_room'), 0)
        self.assertEqual(get_appliance_system_factor('room_air', 'into_separate_duct'), 1)

        with self.assertRaises(SystemExit):
            get_appliance_system_factor('room_air', 'into_mech_vent')

        with self.assertRaises(SystemExit):
            get_appliance_system_factor('room_air', 'invalid_exhaust')

        with self.assertRaises(SystemExit):
            get_appliance_system_factor('invalid_supply', 'into_room')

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
        self.assertEqual(ter_class_to_roughness_coeff('Open terrain'), 1.0)
        self.assertEqual(ter_class_to_roughness_coeff('Country'), 0.9)
        self.assertEqual(ter_class_to_roughness_coeff('Urban'), 0.8)

    def test_orientation_difference(self):
        self.assertEqual(orientation_difference(0, 90), 90)
        self.assertEqual(orientation_difference(0, 450), 90)  # 450 - 360 = 90
        self.assertEqual(orientation_difference(180, 540), 360)

    def test_get_facade_direction(self):
        self.assertEqual(get_facade_direction(True, 0, 5, 0), "Roof10")
        self.assertEqual(get_facade_direction(True, 0, 20, 0), "Roof10_30")
        self.assertEqual(get_facade_direction(True, 0, 45, 0), "Roof30")
        self.assertEqual(get_facade_direction(True, 0, 70, 0), "Windward")
        self.assertEqual(get_facade_direction(True, 180, 70, 0), "Leeward")
        self.assertEqual(get_facade_direction(False, 0, 45, 0), "Roof")
        self.assertEqual(get_facade_direction(False, 0, 70, 0), "Windward")
        self.assertEqual(get_facade_direction(False, 180, 70, 0), "Leeward")

        with self.assertRaises(SystemExit):
            get_facade_direction("invalid", 0, 45, 0)

    def test_get_C_p_path(self):
        self.assertAlmostEqual(get_C_p_path(True, "Open", 10, 0, orientation=0, pitch=70), 0.50)
        self.assertAlmostEqual(get_C_p_path(True, "Normal", 10, 0, orientation=0, pitch=70), 0.25)
        self.assertAlmostEqual(get_C_p_path(True, "Shielded", 10, 0, orientation=0, pitch=70), 0.05)
        self.assertAlmostEqual(get_C_p_path(True, "Open", 30, 0, orientation=0, pitch=70), 0.65)
        self.assertAlmostEqual(get_C_p_path(True, "Normal", 30, 0, orientation=0, pitch=70), 0.45)
        self.assertAlmostEqual(get_C_p_path(True, "Shielded", 30, 0, orientation=0, pitch=70), 0.25)
        self.assertAlmostEqual(get_C_p_path(True, "Open", 60, 0, orientation=0, pitch=70), 0.80)
        self.assertAlmostEqual(get_C_p_path(False, "Normal", 10, 0, orientation=0, pitch=70), 0.05)
        self.assertAlmostEqual(get_C_p_path(False, "Normal", 10, 0, orientation=0, pitch=45), 0.00)

        with self.assertRaises(SystemExit):
            get_C_p_path(True, "Normal", 10, 0)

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
        extcond = ExternalConditions(
            self.simtime,
            self.airtemp,
            self.windspeed,
            self.wind_direction,
            self.diffuse_horizontal_radiation,
            self.direct_beam_radiation,
            self.solar_reflectivity_of_ground,
            self.latitude,
            self.longitude,
            self.timezone,
            self.start_day,
            self.end_day,
            self.time_series_step,
            self.january_first,
            self.daylight_savings,
            self.leap_day_included,
            self.direct_beam_conversion_needed,
            self.shading_segments
        )
        window_part_list = [{'mid_height_air_flow_path': 1.5}]
        self.window = Window(
            extcond,
            h_w_fa=1.6,
            h_w_path=1,
            A_w_max=3,
            window_part_list=window_part_list,
            orientation=0,
            pitch=90,
            altitude=30,
            on_off_ctrl_obj=True
        )

    def test_calculate_window_opening_free_area_ctrl_off(self):
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = False
        self.window._Window__on_off_ctrl_obj = mock_ctrl
        self.assertEqual(self.window.calculate_window_opening_free_area(0.5), 0)

    def test_calculate_window_opening_free_area_ctrl_on(self):
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = True
        self.window._Window__on_off_ctrl_obj = mock_ctrl
        self.assertEqual(self.window.calculate_window_opening_free_area(0.5), 1.5)

    def test_calculate_flow_coeff_for_window_ctrl_off(self):
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = False
        self.window._Window__on_off_ctrl_obj = mock_ctrl
        self.assertAlmostEqual(self.window.calculate_flow_coeff_for_window(0.5), 0)

    def test_calculate_flow_coeff_for_window_ctrl_on(self):
        mock_ctrl = MagicMock()
        mock_ctrl.is_on.return_value = True
        self.window._Window__on_off_ctrl_obj = mock_ctrl
        expected_A_w = 1.5
        expected_flow_coeff = 3600 * self.window._Window__C_D_w * expected_A_w * (2/p_a_ref) ** self.window._Window__n_w
        self.assertAlmostEqual(self.window.calculate_flow_coeff_for_window(0.5), expected_flow_coeff)

    # def test_calculate_flow_from_internal_p(self):
    #     u_site = 5.0
    #     p_a_alt = p_a_ref
    #     T_e = 290.15
    #     T_z = 293.15
    #     p_z_ref = 101325
    #     f_cross = True
    #     shield_class = "Open"
    #     R_w_arg = 0.5
    #
    #     qm_in, qm_out = self.window.calculate_flow_from_internal_p(u_site, T_z, p_z_ref, f_cross, shield_class, R_w_arg)
    #
    #     self.assertAlmostEqual(qm_in, 10 * (p_a_alt / T_e))
    #     self.assertAlmostEqual(qm_out, 10 * (p_a_alt / T_z))


# class TestWindowPart(unittest.TestCase):
#     def setUp(self):
#         # Initialize your WindowPart object here or mock if needed
#         self.window_part = WindowPart(
#             h_w_path=1,
#             h_w_fa=1.6,
#             N_w_div = 1,
#             window_part_number=1
#         )
#
#     def test_calculate_ventilation_through_windows_using_internal_p(self):
#         u_10 = 1 #TODO Find from input file at each timestep from weather file!!!!!!!! Currently defaulted to 7 m/s
#         C_rgh_site = 1
#         u_site = wind_speed_at_zone_level(C_rgh_site, u_10)
#         T_e = 294.95 #TODO Find from input file at each timestep from weather file!!!!!!!! Currently defaulted to 12deg
#         T_z = 299.15 #TODO Find from input file at each timestep from previous timestep!!!!
#         C_w_path = 1398.915788
#         C_p_path = 0.45
#         p_z_ref = 2.5
#         expected_output = -530.0071878
#         self.assertAlmostEqual(
#             self.window_part.calculate_ventilation_through_windows_using_internal_p(
#                 u_site,
#                 T_e,
#                 T_z,
#                 C_w_path,
#                 C_p_path,
#                 p_z_ref,
#                 ),
#             expected_output
#         )
#
#     def test_calculate_height_for_delta_p_w_div_path_i_j(self):
#         window_part_number = 1
#         expected_output = 0.4
#         self.assertAlmostEqual(
#             self.window_part.calculate_height_for_delta_p_w_div_path_i_j(window_part_number), expected_output
#         )
#
#
# class TestInfiltrationVentilation(unittest.TestCase):
#     def setUp(self):
#
#         self.simtime = SimulationTime(0, 2, 1)
#         self.windspeed = [3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4]
#         self.wind_direction = [200, 220, 230, 240, 250, 260, 260, 270]
#         self.airtemp = [21.8, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0]
#         self.diffuse_horizontal_radiation = [333, 610, 572, 420, 0, 10, 90, 275]
#         self.direct_beam_radiation = [420, 750, 425, 500, 0, 40, 0, 388]
#         self.solar_reflectivity_of_ground = [0.2] * 8760
#         self.latitude = 51.42
#         self.longitude = -0.75
#         self.timezone = 0
#         self.start_day = 0
#         self.end_day = 0
#         self.time_series_step = 1
#         self.january_first = 1
#         self.daylight_savings = "not applicable"
#         self.leap_day_included = False
#         self.direct_beam_conversion_needed = False
#         self.shading_segments = [
#             {"number": 1, "start": 180, "end": 135},
#             {"number": 2, "start": 135, "end": 90},
#             {"number": 3, "start": 90, "end": 45},
#             {"number": 4, "start": 45, "end": 0},
#             {"number": 5, "start": 0, "end": -45},
#             {"number": 6, "start": -45, "end": -90},
#             {"number": 7, "start": -90, "end": -135},
#             {"number": 8, "start": -135, "end": -180}
#         ]
#         extcond = ExternalConditions(
#             self.simtime,
#             self.airtemp,
#             self.windspeed,
#             self.wind_direction,
#             self.diffuse_horizontal_radiation,
#             self.direct_beam_radiation,
#             self.solar_reflectivity_of_ground,
#             self.latitude,
#             self.longitude,
#             self.timezone,
#             self.start_day,
#             self.end_day,
#             self.time_series_step,
#             self.january_first,
#             self.daylight_savings,
#             self.leap_day_included,
#             self.direct_beam_conversion_needed,
#             self.shading_segments
#         )
#
#         window_part_list = [{'mid_height_air_flow_path': 1.5}]
#         self.window = Window(
#             extcond,
#             h_w_fa=1.6,
#             h_w_path=1,
#             A_w_max=3,
#             window_part_list=window_part_list,
#             orientation=0,
#             pitch=0,
#             altitude=30,
#             on_off_ctrl_obj= False,
#         )
#
#         self.infilvent = InfiltrationVentilation(
#             extcond,
#             simulation_time=1,
#             f_cross=1,
#             shield_class="Normal",
#             C_rgh_site=1,
#             windows = [self.window]
#             )
#
#     def test_whole(self):
#         p_z_ref = 0.0
#         expected_output = -213.748653694353 #TODO Check val against spreadsheet
#         self.assertAlmostEqual(
#             self.infilvent.calculate_internal_reference_pressure(p_z_ref)[0],
#             expected_output
#             )
#


if __name__ == '__main__':
    unittest.main()
