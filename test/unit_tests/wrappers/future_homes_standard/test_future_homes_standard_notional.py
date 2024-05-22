#!/usr/bin/env python3

"""
This module contains unit tests for the notional building
"""

# Standard library imports
import unittest
import json
import os, sys
from copy import deepcopy

# Set path to include modules to be tested (must be before local imports)
from unit_tests.common import test_setup
test_setup()

# Local imports
from core.simulation_time import SimulationTime
from core.space_heat_demand.building_element import HeatFlowDirection
from wrappers.future_homes_standard.future_homes_standard import calc_TFA
from wrappers.future_homes_standard import future_homes_standard_notional



class NotionalBuildingHeatPump(unittest.TestCase):
	""" Unit tests for Notional Building """

	def setUp(self):
		self.maxDiff=None

		this_directory = os.path.dirname(os.path.relpath(__file__))
		file_path =  os.path.join(this_directory, "test_future_homes_standard_notional_input_data.json")
		with open(file_path) as json_file:
			self.project_dict = json.load(json_file)
		# Determine cold water source
		cold_water_type = list(self.project_dict['ColdWaterSource'].keys())
		if len(cold_water_type) == 1:
			self.cold_water_source = cold_water_type[0]
		else:
			sys.exit('Error: There should be exactly one cold water type')

		# Defaults
		self.hw_timer = "hw timer"
		self.hw_timer_eco7 = "hw timer eco7"
		self.notional_HP = 'notional_HP'
		self.is_notA = True
		self.is_FEE  = False
		self.energysupplyname_main = 'mains elec' 
		self.TFA = calc_TFA(self.project_dict)
		self.opening_lst = ['open_chimneys', 'open_flues', 'closed_fire', 'flues_d', 'flues_e',
						'blocked_chimneys', 'passive_vents', 'gas_fires']
		self.table_R2 = {
			'E1' : 0.05,
			'E2' : 0.05,
			'E3' : 0.05,
			'E4' : 0.05,
			'E5' : 0.16,
			'E19' : 0.07,
			'E20' : 0.32,
			'E21' : 0.32,
			'E22' : 0.07,
			'E6' : 0,
			'E7' : 0.07,
			'E8' : 0,
			'E9' : 0.02,
			'E23' : 0.02,
			'E10' : 0.06,
			'E24' : 0.24,
			'E11' : 0.04,
			'E12' : 0.06,
			'E13' : 0.08,
			'E14' : 0.08,
			'E15' : 0.56,
			'E16' : 0.09,
			'E17' : -0.09,
			'E18' : 0.06,
			'E25' : 0.06,
			'P1' : 0.08,
			'P6' : 0.07,
			'P2' : 0,
			'P3' : 0,
			'P7' : 0.16,
			'P8' : 0.24,
			'P4' : 0.12,
			'P5' : 0.08 ,
			'R1' : 0.08,
			'R2' : 0.06,
			'R3' : 0.08,
			'R4' : 0.08,
			'R5' : 0.04,
			'R6' : 0.06,
			'R7' : 0.04,
			'R8' : 0.06,
			'R9' : 0.04,
			'R10' : 0.08,
			'R11' : 0.08
			}

	def test_edit_lighting_efficacy(self):

		project_dict = deepcopy(self.project_dict)
		future_homes_standard_notional.edit_lighting_efficacy(project_dict)

		for zone in project_dict['Zone'].values():
			self.assertTrue("Lighting" in zone)
			self.assertEqual(zone["Lighting"]["efficacy"], 120)

	def test_edit_infiltration(self):

		project_dict = deepcopy(self.project_dict)
		is_notA = False
		
		# Loop through zones to sum up volume.
		total_volume = 0
		for zones, zone_data in project_dict['Zone'].items():
			total_volume += zone_data['volume']
		
		future_homes_standard_notional.edit_infiltration(project_dict, is_notA, total_volume)
		self.assertEqual(project_dict["Infiltration"]["test_type"], "50Pa")
		self.assertEqual(project_dict["Infiltration"]["test_result"], 1.25)

		self.assertTrue("NumberOfWetRooms" in project_dict)
		wet_rooms_count = project_dict["NumberOfWetRooms"]
		self.assertTrue(wet_rooms_count > 1)
		self.assertTrue("extract_fans" in project_dict["Infiltration"])
		self.assertEqual(project_dict["Infiltration"]["extract_fans"], 2)

		project_dict = deepcopy(self.project_dict)
		is_notA = True
		future_homes_standard_notional.edit_infiltration(project_dict, is_notA, total_volume)
		self.assertEqual(project_dict["Infiltration"]["test_type"], "50Pa")
		self.assertEqual(project_dict["Infiltration"]["test_result"], 1.0)

		for opening in self.opening_lst:
			self.assertEqual(project_dict["Infiltration"][opening], 0)

		self.assertTrue("NumberOfWetRooms" in project_dict)
		wet_rooms_count = project_dict["NumberOfWetRooms"]
		self.assertTrue(wet_rooms_count > 1)
		self.assertTrue("extract_fans" in project_dict["Infiltration"])
		self.assertEqual(project_dict["Infiltration"]["extract_fans"], 0)

	def test_edit_opaque_ajdZTU_elements(self):

		project_dict = deepcopy(self.project_dict)
		future_homes_standard_notional.edit_opaque_ajdZTU_elements(project_dict)

		for zone in project_dict["Zone"].values():
			for building_element in zone["BuildingElement"].values():
				if building_element["pitch"] == HeatFlowDirection.DOWNWARDS:
					self.assertEqual(building_element["u_value"], 0.13)
				elif building_element["pitch"] == HeatFlowDirection.UPWARDS:
					self.assertEqual(building_element["u_value"], 0.11)
				elif building_element["pitch"] == HeatFlowDirection.HORIZONTAL:
					if "is_external_door" in building_element:
						if building_element["is_external_door"]:
							self.assertEqual(building_element["u_value"], 1.0)
						else:
							self.assertEqual(building_element["u_value"], 0.18)
					else:
						self.assertEqual(building_element["u_value"], 0.18)

	def test_edit_ground_floors(self):

		project_dict = deepcopy(self.project_dict)
		future_homes_standard_notional.edit_ground_floors(project_dict)

		for zone in project_dict["Zone"].values():
			for building_element in zone["BuildingElement"].values():
				if building_element["type"] == "BuildingElementGround":
					self.assertEqual(building_element["u_value"], 0.13)
					self.assertEqual(building_element["r_f"], 6.12)
					self.assertEqual(building_element["psi_wall_floor_junc"], 0.16)

	def test_edit_thermal_bridging(self):

		project_dict = deepcopy(self.project_dict)
		future_homes_standard_notional.edit_thermal_bridging(project_dict)

		for zone in project_dict["Zone"].values():
			if "ThermalBridging" in zone:
				for thermal_bridge in zone["ThermalBridging"].values():
					if thermal_bridge["type"] == "ThermalBridgePoint":
						self.assertEqual(thermal_bridge["heat_transfer_coeff"], 0.0)
					elif thermal_bridge["type"] == "ThermalBridgeLinear":
						junction_type = thermal_bridge["junction_type"]
						self.assertTrue(junction_type in self.table_R2) 
						self.assertEqual(
							thermal_bridge["linear_thermal_transmittance"],
							self.table_R2[junction_type],
						)

	def test_calc_max_glazing_area_fraction(self):
		project_dict = {
			"Zone": {
				"test_zone": {
					"BuildingElement": {
						"test_rooflight": {
							"type": "BuildingElementTransparent",
							"pitch": 0.0,
							"height": 2.0,
							"width": 1.0,
							}
						}
					}
				}
			}

		project_dict["Zone"]["test_zone"]["BuildingElement"]["test_rooflight"]["u_value"] = 1.5
		self.assertEqual(
			future_homes_standard_notional.calc_max_glazing_area_fraction(project_dict, 80.0),
			0.24375,
			"incorrect max glazing area fraction",
			)

		project_dict["Zone"]["test_zone"]["BuildingElement"]["test_rooflight"]["u_value"] = 1.0
		self.assertEqual(
			future_homes_standard_notional.calc_max_glazing_area_fraction(project_dict, 80.0),
			0.25,
			"incorrect max glazing area fraction",
			)

		project_dict["Zone"]["test_zone"]["BuildingElement"]["test_rooflight"]["u_value"] = 1.5
		project_dict["Zone"]["test_zone"]["BuildingElement"]["test_rooflight"]["pitch"] = 90.0
		self.assertEqual(
			future_homes_standard_notional.calc_max_glazing_area_fraction(project_dict, 80.0),
			0.25,
			"incorrect max glazing area fraction when there are no rooflights",
			)

	def test_edit_bath_shower_other(self):

		project_dict = deepcopy(self.project_dict)
		future_homes_standard_notional.edit_bath_shower_other(project_dict, self.cold_water_source)

		expected_bath = {
			"medium": {
				"ColdWaterSource": self.cold_water_source,
				"flowrate": 12,
				"size": 73
			}
		}

		expected_shower = {
			"mixer": {
				"ColdWaterSource": self.cold_water_source,
				"flowrate": 8,
				"type": "MixerShower"
			}
		}

		expected_other = {
			"other": {
				"ColdWaterSource": self.cold_water_source,
				"flowrate": 6
			}
		}

		self.assertDictEqual(project_dict['HotWaterDemand']['Bath'], expected_bath)
		self.assertDictEqual(project_dict['HotWaterDemand']['Shower'], expected_shower)
		self.assertDictEqual(project_dict['HotWaterDemand']['Other'], expected_other)

	def test_add_wwhrs(self):
		project_dict = deepcopy(self.project_dict)
		future_homes_standard_notional.add_wwhrs(project_dict, self.cold_water_source, self.is_notA, self.is_FEE)

		expected_wwhrs = {
			"Notional_Inst_WWHRS": {
				"ColdWaterSource": self.cold_water_source,
				"efficiencies": [50, 50],
				"flow_rates": [0, 100],
				"type": "WWHRS_InstantaneousSystemB",
				"utilisation_factor": 0.98
			}
		}

		if project_dict['General']['storeys_in_building'] > 1 and self.is_notA and not self.is_FEE:
			self.assertIn("WWHRS", project_dict)
			self.assertDictEqual(project_dict['WWHRS'], expected_wwhrs)
			self.assertEqual(project_dict['HotWaterDemand']['Shower']['mixer']["WWHRS"], "Notional_Inst_WWHRS")
		else:
			self.assertNotIn("WWHRS", project_dict)
			self.assertNotIn("WWHRS", project_dict['HotWaterDemand']['Shower']['mixer'])

	def test_calculate_daily_losses(self):
		expected_cylinder_vol = 265
		daily_losses = future_homes_standard_notional.calculate_daily_losses(expected_cylinder_vol)
		expected_daily_losses = 1.03685  

		self.assertAlmostEqual(daily_losses, expected_daily_losses, places=5)

	def test_edit_storagetank(self):
		project_dict = deepcopy(self.project_dict)
		future_homes_standard_notional.edit_storagetank(project_dict, self.cold_water_source, self.TFA)

		expected_primary_pipework_dict = [
				{
					"location": "internal",
					"internal_diameter_mm": 26,
					"external_diameter_mm": 28,
					"length": 2.5,
					"insulation_thermal_conductivity": 0.035,
					"insulation_thickness_mm": 35,
					"surface_reflectivity": False,
					"pipe_contents": "water"
				}
			]

		expected_hotwater_source = {
			'hw cylinder': {
				'ColdWaterSource': self.cold_water_source,
				'HeatSource': {
					self.notional_HP: {
						'ColdWaterSource': self.cold_water_source,
						'EnergySupply': self.energysupplyname_main,
						'heater_position': 0.1,
						'name': self.notional_HP,
						'temp_flow_limit_upper': 60,
						'thermostat_position': 0.1,
						'type': 'HeatSourceWet'
					}
				},
				'daily_losses': 0.46660029577109363, 
				'type': 'StorageTank',
				'volume': 80.0,
				'primary_pipework': expected_primary_pipework_dict,
			}
		}
		self.assertDictEqual(project_dict['HotWaterSource'], expected_hotwater_source)

	def test_calc_daily_hw_demand(self):
		project_dict = deepcopy(self.project_dict)
		cold_water_source_name = list(project_dict['ColdWaterSource'].keys())[0]

		# Add notional objects that affect HW demand calc
		future_homes_standard_notional.edit_bath_shower_other(project_dict, cold_water_source_name)

		daily_HWD = future_homes_standard_notional.calc_daily_hw_demand(
			project_dict,
			self.TFA,
			cold_water_source_name,
			)

		expected_result = [
			4.3341503174998195, 4.528233662400783, 2.952480340848181, 9.912848333916656,
			2.14593941192176, 7.839047556105698, 5.593482008539087, 8.490968479190418,
			4.3280335057026225, 3.7267492037965693, 7.560370974600809, 2.8912417667781267,
			9.554040386689849, 14.009850787544375, 8.16397551908856, 4.9601114402192605,
			9.883640560083778, 8.917710004470282, 6.512065577322665, 5.152797092091901,
			4.626834031773985, 2.4715486571521135, 3.957855936595069, 6.4300442961001005,
			2.451227393321086, 5.588862555772761, 3.0367173173208957, 3.0953279076013462,
			12.130012276436213, 8.537397523817853, 5.4832904286805615, 3.662436098554994,
			7.10813005228043, 4.114716472817403, 2.686854959655073, 4.949437292101665,
			5.0641828336586885, 4.671913789530207, 11.061832424146727, 4.281713836897776,
			4.136760305488726, 6.4327488216674915, 2.9505957668026057, 4.669670708660712,
			8.384146737840796, 5.681399006650918, 3.437417212501493, 8.454515903807692,
			4.387383301996531, 4.6714098188257, 5.6345459946921785, 4.864782514444926,
			2.3490976500850342, 12.92419384596457, 11.675200853459271, 8.00142792372303,
			8.459858573268715, 4.881460610085707, 4.251633131182075, 4.443334899139328,
			3.9848171664303838, 13.941465160573431, 6.377571032344063, 4.746006340789115,
			6.015655025826625, 2.8710495788845884, 4.543554461924863, 2.8810201917124525,
			2.736160922728636, 5.685579687444038, 4.173597188845819, 2.425801822008035,
			7.278261958786164, 11.02348669131125, 2.1453046378019294, 7.572220224942638,
			7.443258380196331, 5.078503465513183, 9.500568059026005, 6.530995310101692,
			3.9821055957916904, 7.379715396210915, 4.790149238825491, 8.612028611961865,
			3.594698857936515, 3.1666677273403696, 3.5495946066898876, 3.4423410992413133,
			5.530634116914925, 1.344700663671217, 10.103510586450666, 7.951072433934045,
			3.092049680650906, 5.6388811652306305, 1.9411377590574863, 10.135995838844835,
			8.162842161089236, 4.255178534854902, 5.063108804208152, 6.462459501978399,
			3.8761700508863046, 3.356788386932129, 5.157650957717084, 3.953354606176739,
			2.2340750411451, 9.129323287111163, 2.6354859204751864, 4.142934199810316,
			5.550485978147245, 4.7575615268176055, 5.044028278886362, 7.767042770644887,
			1.8372028775446527, 1.4580044725283314, 4.662769801352579, 5.667599073963659,
			4.843165335206191, 5.247006602705838, 5.200413478774417, 9.109415885695181,
			3.7919977648175736, 2.660729398583966, 5.995818074245633, 3.926198032328161,
			2.1815848863803593, 3.0920666560666366, 8.9027810650168, 5.624847440609495,
			5.287529988635119, 12.455975244709801, 4.832341530544595, 2.636237111814051,
			3.6736596060664306, 5.206797477425751, 2.563317105127831, 2.6741029291896066,
			2.6351780016247983, 2.541670841654962, 4.279025140582785, 9.834472756769351,
			8.39491048627184, 1.7265904344474459, 6.952817101863827, 3.366594694863419,
			6.8990584795838465, 4.161482434755841, 6.1706533613055345, 4.6842792728814375,
			2.406592506679962, 6.551595789874675, 5.371462158164681, 2.1238123679614977,
			3.384524950259914, 7.668197233164457, 6.630784552849815, 1.797856618813871,
			6.854706873158281, 3.654039152253662, 3.641854130547038, 3.071191462561716, 
			7.099483219895497, 2.2285553491432655, 1.8018910153200316, 2.7325200117067965,
			3.886299868038572, 6.758611981997705, 1.702899597258322, 9.163137734039607,
			4.393874669523344, 8.607602914858292, 4.764574153609988, 2.7781012604017725,
			3.256961260547432, 5.790739097565675, 5.489965827480602, 3.278646402157827,
			6.9450884336092775, 6.33211612472772, 2.319167253900556, 6.2839545937216235,
			2.2261824029268364, 2.1187647798959732, 5.24530806417893, 4.587582363135176,
			6.598403550227953, 1.902360047621897, 6.125892175663611, 4.577767527415925,
			2.5264312056810256, 2.4186806847367173, 4.109524957828367, 4.5431356675508265,
			4.622219965944446, 6.346439902217354, 3.327746055061125, 4.6167899450180485,
			3.0269688727026267, 4.71149385039359, 3.6253216810472426, 2.6973485739052356,
			3.7285528972282282, 3.7246692499353666, 2.404616461907114, 6.727998143446556,
			2.9229375882717186, 6.151587706861329, 3.1791438393788294, 2.2180981973947316,
			3.807513495341508, 3.1878715108220383, 5.134172930224498, 2.181472620635672,
			4.52962256830279, 6.475625336106768, 6.731396632895259, 2.951909866399425,
			6.419903376239247, 5.955578930380006, 3.3865488040052454, 7.226242470457771,
			5.080457506086688, 3.6817701660219075, 4.78909384474009, 5.19753833823671,
			3.271072940788457, 4.748188712662961, 5.873011500050255, 3.3289382019179836,
			3.115004162176948, 7.77864887639864, 6.029558451449114, 7.342234170324697,
			3.4968873763128694, 6.0763663686549005, 4.052239154994528, 1.7941894913660288,
			3.972065081568952, 3.6721045869684703, 4.417872211866104, 4.332546997034271,
			2.331384163682071, 3.5660652145497638, 2.633212992556934, 8.601223358910667,
			2.224133483142877, 6.908615572268194, 3.6672414661634063, 3.244348748515663,
			3.953877423445249, 3.2980397381155484, 2.0990194019903274, 2.2529294305923244,
			2.7837635242800642, 4.416260762981242, 2.680793027765785, 5.246734963750853,
			6.267578596147782, 1.8027881613921426, 2.225316243514767, 2.3086280621929536,
			5.156102424165171, 2.4644638941665047, 6.083008618573675, 6.342365342516377,
			4.9891199467771585, 2.788894237765501, 3.4374660930458756, 4.302929277690868,
			1.771437713744007, 2.646003149720884, 3.436011561931826, 3.1695552150406474,
			6.1933250861257445, 6.396884463462153, 6.875296209759092, 9.808317366580988,
			3.043560493812551, 5.177909233431707, 2.9906003446877416, 2.6283745751420797,
			6.601087404738503, 4.3520393915461515, 6.857964713951961, 2.3117198503005247,
			7.3722894734520565, 2.3733616406626843, 3.8875370506469804, 4.705431309519489,
			5.395071042705451, 3.0708540318004682, 8.31527551279142, 2.207888582560001,
			3.4975051317365655, 5.248140978371152, 1.9849808540767877, 3.562055310877185,
			3.998211941544952, 5.543123433716354, 4.86883377665936, 12.943779816578186,
			3.8343068524297124, 4.3031456558015835, 6.397377739017183, 1.4305159563541552,
			5.401873335555963, 5.664951518594635, 7.023916217583812, 11.265977467697146,
			7.209963890943832, 4.170380935419934, 3.419470770412884, 7.34111937074007,
			2.1061939884607646, 5.918446976996651, 12.701887566931987, 7.0402610434791475,
			4.957912896958568, 2.768022991771641, 3.952288867304357, 3.5534884122256067,
			3.518438944582187, 4.360340982885726, 9.30928613535108, 3.900823088096254,
			4.940061186437218, 2.990702786026996, 5.780278774801188, 8.955066803631855,
			4.605983922955088, 4.743906473632196, 2.101979537680681, 5.528142575883533,
			5.421992062824179, 2.3240186021328397, 3.725376342488244, 4.342109883187042,
			4.400764780713904, 4.710800022372122, 4.499907913889762, 7.387536031498263,
			3.875030278666053, 4.21543184591399, 6.724348261923255, 5.691063560583595,
			10.179806210378878, 11.851777477398695, 3.6799355563405283, 12.041830823674237,
			3.5013477634785364, 5.012822710791708, 5.249296678907812, 3.197227011583186,
			5.250257898981622, 4.953269956752331, 5.811966348520955, 5.9213439498817255,
			3.3835105805717656, 10.621876797801443, 6.970131083028192, 4.11038227875488,
			7.584389894208156, 7.17708330848541, 3.486247733425392, 5.31319703434393,
			5.575097758716417]
		self.assertEqual(len(daily_HWD),len(expected_result))
		for x, y in zip(daily_HWD,expected_result):
			self.assertAlmostEqual(x, y, places=5, msg="incorrect daily hot water demand calculated")

	def test_edit_hot_water_distribution(self):

		project_dict = deepcopy(self.project_dict)
		future_homes_standard_notional.edit_hot_water_distribution(project_dict, self.TFA)

		expected_hot_water_distribution_inner_dict = [
			{
				"location": "internal",
				"external_diameter_mm": 27,
				"insulation_thermal_conductivity": 0.035,
				"insulation_thickness_mm": 20, 
				"internal_diameter_mm": 25, 
				"length": 8.0,
				"pipe_contents": "water",
				"surface_reflectivity": False
			}
		]

		self.assertDictEqual(project_dict['HotWaterDemand']['Distribution'][0], expected_hot_water_distribution_inner_dict[0])

	def test_edit_spacecoolsystem(self):

		project_dict = deepcopy(self.project_dict)
		project_dict['PartO_active_cooling_required'] = True

		future_homes_standard_notional.edit_spacecoolsystem(project_dict)

		for space_cooling_name, system in project_dict['SpaceCoolSystem'].items():
			self.assertEqual(system['efficiency'], 5.1)
			self.assertEqual(system['frac_convective'], 0.95)


	def test_add_solar_PV_house_only(self):

		project_dict = deepcopy(self.project_dict)
		expected_result = {'PV1': {
					'EnergySupply': 'mains elec',
					'orientation360': 180, 
					'peak_power': 4.444444444444445,
					'inverter_peak_power': 4.444444444444445,
					'inverter_is_inside': False,
					'pitch': 45,
					'type': 'PhotovoltaicSystem', 
					'ventilation_strategy': 'moderately_ventilated',
					'shading': [],
					'base_height': 1,
					'width': 6.324555320336759,
					'height': 3.1622776601683795
					}
			}

		future_homes_standard_notional.add_solar_PV(project_dict, self.is_notA, self.is_FEE, self.TFA)

		self.assertDictEqual(project_dict['OnSiteGeneration'], expected_result)

