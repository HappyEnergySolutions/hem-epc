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
				1.9247705151905075, 5.576203038843596, 7.6007157714945075, 7.449862571901721, 
				7.461412530591756, 3.7286348666793794, 2.3556348486180076, 9.244086081999619, 
				7.809417885183313, 6.720229563250378, 9.309311605930931, 6.4626685134725, 
				4.926337875707286, 2.955998159025295, 4.378691240445834, 4.183481647765038, 
				2.8501758203228684, 3.9789394569708225, 3.6457378380926326, 3.5542994822205465, 
				7.5509033652933395, 8.588631512469588, 3.3982177377487055, 9.837603310451735, 
				1.7405253832752825, 5.647133414069438, 5.267627347117556, 4.695838488918805, 
				9.155438749768443, 4.288055751730484, 5.621785072585681, 1.8740633510531937, 
				4.331598555562393, 1.826166638255688, 3.68962861221586, 2.219500171925045, 
				1.7967277069158922, 4.317531786893869, 2.57706747992738, 12.306282500041988, 
				2.8753642751239674, 3.7600221662740894, 7.360079797196356, 2.6296124207791345, 
				7.807057152573838, 4.43609522704038, 1.9156220967756887, 5.284452049284063, 
				2.4949323051085392, 6.497533306250856, 3.824180666742241, 9.728040912664783, 
				1.814920720580427, 5.55633979352759, 2.6953349766591557, 5.095593369748756, 
				8.561784374656341, 8.156292707910048, 8.475773955460514, 5.0216984064446315, 
				3.3270019319900848, 9.907481952712754, 4.543546158764719, 2.9445325844941674, 
				4.288447997961151, 2.1088537397078175, 5.750511597879198, 2.5039708929181157, 
				8.375000524872696, 2.7868751749184786, 3.511742128969035, 5.85703895590205, 
				2.105618084694723, 8.036785305151378, 3.0368154032538444, 1.6594446006198589, 
				4.613839563966503, 2.3055377201064493, 5.658198924950215, 5.407084330954116, 
				4.542787190556694, 3.270221582578504, 5.987669970564481, 4.42558556578354, 
				8.714265525023105, 4.5049508141313686, 5.483469087886154, 3.9045131886808133, 
				6.794033200950009, 6.047933970327377, 5.795256117004792, 4.3744770522502625, 
				1.7876728415727776, 2.9060549429238627, 3.7227364706001675, 3.009488393003571, 
				2.759132853869388, 6.335308821993266, 3.9259359337662816, 4.383460811361665, 
				6.6585522587615475, 2.081858784992064, 2.1247837102426796, 6.227994536424524, 
				2.433778062146155, 1.908817497769811, 3.5887148755723746, 7.636320821287575, 
				3.618316428089196, 5.355530952160414, 2.9681786058728816, 2.1597750260596595, 
				3.040417418105342, 4.609059851140694, 3.583962229108492, 3.3040593630692907, 
				6.3482511235842916, 2.613016804330107, 6.909558537262041, 5.800486476904296, 
				3.8753800442292112, 1.2409240762417555, 4.029465630663848, 1.6107646096574633, 
				4.631302847695539, 8.855234198347574, 4.197124682287838, 2.5210598417535834, 
				1.6581406681030086, 5.92361889002503, 5.8780307729859045, 3.9856748937058715, 
				4.271843630442291, 4.253576957532686, 7.591420868012066, 2.3114540617002106, 
				3.017444562575851, 5.904036521258879, 2.204938284391645, 2.2754858559645026, 
				3.6840009029293195, 3.089890246704239, 4.253465238337842, 2.8324597660832893, 
				3.1612981304237384, 8.325633143994937, 1.8553836461789126, 2.2969172668319158, 
				2.397706693159479, 3.609517691408761, 10.08182682035413, 1.8217819704354354, 
				3.3592832481688077, 2.2211629069161405, 5.567710458036769, 1.3306568484728694, 
				5.901484368346956, 3.561281306410421, 3.8332381578251282, 4.94069039508088, 
				4.08203202380226, 1.9418831608216365, 1.2464840645384074, 2.6492862159406174, 
				1.7845473877485638, 5.166469854690617, 3.1823256992387385, 5.092541331537495, 
				3.6610555908624582, 3.789039816649784, 4.723335268842766, 1.6700781436939853, 
				1.2551420298064355, 7.732197294565827, 4.260643127341771, 6.152444120828289, 
				2.227502511042676, 1.3340698420794308, 1.6510608368657897, 4.39552333267791, 
				1.6351642634229449, 6.720559087600739, 7.567106844111134, 1.2519921711264994, 
				1.4799154955400764, 1.8700439605296832, 1.093617514945719, 9.01275905028318, 
				4.061754231796428, 3.164922807079911, 3.143045427063748, 1.5041370739547428, 
				3.2724657427650397, 3.417354138344965, 6.542082791701956, 5.041036314516693, 
				1.6045703502330106, 3.3414484076218662, 2.7331540049373424, 3.79330061680888, 
				8.63779421882033, 3.1801753567323807, 4.895499582941207, 1.2561920524543828, 
				3.4964415152459996, 4.782566213187739, 4.551034876923523, 2.73614901845206, 
				1.7168281520084105, 3.9217030138268765, 7.248845868769475, 1.8022793537823816, 
				5.481676355430747, 8.653978722908901, 5.951251247784173, 2.888960086348835, 
				3.750271258530173, 4.517376304949411, 6.051232026772094, 3.5886647912475036, 
				2.037234182343205, 5.271392422028121, 2.8572620643850284, 4.773005975750628, 
				6.66144901036031, 3.6212058838221375, 2.5257762803929107, 2.5906765222752455, 
				2.1090611314869174, 6.929197380913999, 1.4098980958771328, 7.496508082680751, 
				5.608986478326592, 2.175678455800954, 6.6351554715417445, 3.805222198144343, 
				4.523453262751246, 1.8416115511475466, 5.044645652087459, 1.4989714285040214, 
				5.844474409322508, 4.536862694476934, 1.3965850769957864, 4.149045526448823, 
				2.7871770590564218, 3.052621019556693, 3.870741903589138, 1.6479621875927128, 
				6.834061150286603, 3.6489191796482485, 3.4859686803754033, 5.409698524229855, 
				1.7565170501496026, 4.283453014699891, 5.128253620366694, 4.869904892953897, 
				2.2324390356156365, 4.614479831383094, 5.666982084230242, 3.340756906512815, 
				3.5150237548404157, 4.993388314090618, 1.7142049244624797, 1.9049902623443256, 
				4.402662535986304, 8.771161770936283, 4.042976328289106, 3.8639348269469123, 
				2.7236767359560314, 1.7110462015095553, 1.6382477505296515, 4.569157052294179, 
				2.054799833316604, 4.0237481102445996, 6.56031064983421, 2.691363891269495, 
				2.588759457744727, 2.9779783115754013, 3.126843169996894, 3.885405142958953, 
				8.053033414022122, 2.77506564016161, 3.0381062855040297, 9.90450274144717, 
				4.886805876724099, 3.330121759629845, 2.1624814665627743, 3.531203591624277, 
				1.3779531011260544, 1.9168434526044662, 3.0949139923816262, 3.657899611662933, 
				2.2883012081393046, 5.967044820769308, 3.881705509404706, 3.5073762276178146, 
				3.3449301687443573, 7.45422464851573, 5.932213161460171, 5.21131900484489, 
				1.5239650565327352, 3.536571967919709, 1.932913987992797, 3.1286191235700156, 
				9.524030341529306, 5.428105346824928, 3.2860976763418686, 6.331638947122046, 
				7.701823489325471, 2.6230074721579166, 2.149101843913856, 3.3708235823553254, 
				3.2545080383982756, 3.4500463414113263, 2.3467076117668233, 10.675412547771414, 
				2.5992125777205843, 3.3360493969934764, 3.840959539506068, 9.850869691653068, 
				3.060016235742392, 2.253805838484651, 3.712146561928004, 5.439778162375586, 
				10.03866779257671, 1.94369044273424, 4.191128810936307, 2.3592056494636005, 
				4.499657272276414, 12.942247872384844, 6.581192605543767, 7.549078732731062, 
				3.49403131303363, 8.340052577722927, 5.494971722668838, 13.511708835252188, 
				4.693266365762429, 1.7489836873383677, 4.9237907492514035, 4.014679006692068, 
				3.32372447820178, 1.7182659660860025, 16.998877577184835, 3.467478966807464, 
				4.433296318304915, 6.181473028863488, 3.524968879202839, 2.892857484960585, 
				2.8087293669247653, 5.579701659245514, 2.4146151787212347, 4.091392881686932, 
				6.685613403077936, 7.926823659636203, 4.431672187411348, 8.485557188901405, 
				3.751914981465912, 2.5251253885007907, 6.250233950684245, 2.848781401781672, 
				4.347786769133044, 4.066268433487575, 9.530055175582689, 5.614737683967288, 
				2.3168528411417855]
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

