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
			4.494866624219391, 3.6262929661140393, 2.4792292219363534, 7.3969059497994865, 
			2.334290833000372, 8.938831222369116, 4.218109245384847, 3.209583703227462, 
			1.562913391249543, 8.846662366836483, 2.5738962987979472, 3.815885781982395, 
			1.8643761342051461, 1.4564998047801023, 7.271858996569501, 2.9833503486722512, 
			4.21742434306632, 8.086072907696455, 4.143413064750271, 5.363210797769195, 
			4.512541604865549, 4.5358671904560985, 2.7857687977141596, 1.756012717572597, 
			10.333211623720876, 2.0533256568949536, 10.584696151565302, 2.911669375799229, 
			6.246398935042145, 1.669670105318457, 13.697943500197916, 3.492087111231954, 
			7.271874351886644, 3.452948845458701, 12.265000228250614, 4.392672154556573, 
			1.6028771659496912, 2.5058963927074895, 2.075293843606148, 2.949279475580222, 
			8.39220920321627, 7.314951072027726, 3.8238937613049946, 6.812712493984372, 
			4.537127728764958, 6.858233389853896, 3.9941281616321027, 6.612136728233484, 
			10.073004625703323, 7.138914899197273, 1.5377879632668525, 2.519209225642353, 
			3.597469959227343, 2.677722497971631, 6.641600203287787, 2.108183420048377, 
			2.0324151238352606, 4.502571765111801, 1.6287189927962715, 5.1840277243641095, 
			2.1973324828728598, 5.538684171666792, 1.6808281306652284, 5.413255340871867, 
			2.502555464612945, 6.967457035298804, 4.018149967311069, 3.598667197534451, 
			2.219729051473083, 6.818451857176453, 5.796189225222955, 7.700525155910645, 
			1.963562269528075, 4.990639078067053, 11.25512488529317, 7.7931223673313275, 
			4.503645089366429, 8.379833734745255, 3.3080027509637553, 5.125036944678628, 
			5.059870673146091, 6.976241946425854, 9.280525199389764, 6.879123493336726, 
			3.7542978536142284, 1.0782890932651108, 6.593085662778392, 5.7746999922120015, 
			3.974351968369922, 9.8172995461514, 2.954559349659662, 5.318321839987382, 
			3.3213819919472383, 7.238785487773113, 0.975438526348773, 6.470968781338702, 
			3.679991780433049, 3.662642886500485, 3.4487026736302777, 2.836638476910602, 
			4.504302459687092, 4.56738717908232, 1.280400852785038, 9.635660153417774, 
			2.3614201923456397, 4.986768925069129, 5.281848506501075, 3.238066845393417, 
			6.570173400980492, 2.659608088311913, 3.42490443668706, 1.740351460315876, 
			9.599864960640646, 4.369113075109336, 3.804201887494983, 4.288625543767829, 
			8.327750954406701, 3.6774875962929796, 9.929521288784244, 5.062516904173655, 
			1.2952337116559007, 3.821798499477692, 2.713236017892259, 4.188750759689201, 
			3.086301407667269, 5.419182763235197, 2.4073147138874753, 4.213814051467209, 
			1.4251763271057123, 4.638649918105611, 1.8216774464333803, 7.563505390005952, 
			3.5552417215578638, 4.493983266747359, 3.6876604931200268, 2.4543160318961528, 
			6.607387606094415, 9.68139754885381, 4.386150963483147, 8.17494299730526, 
			6.319800378842087, 11.467482765051138, 4.41316802526174, 4.995224182422503, 
			9.059519529597852, 3.375515285218861, 7.705410005250145, 6.625731697949961, 
			4.175477039072183, 6.813313730691215, 7.431397132641213, 3.2631899144907375, 
			5.069991193370281, 2.5446517290211514, 6.0808299122903104, 3.258481663966278, 
			3.2938506150971927, 1.8260826000310024, 2.729928820674345, 6.421707593631662, 
			7.33598893338676, 6.874900158873486, 2.46292603923992, 2.822974223355313, 
			4.033976967656679, 7.148837475668896, 3.5278223212553437, 1.6660138380568987, 
			3.4585555312433574, 4.197013547018918, 4.16975870859787, 5.5993246828596765, 
			5.761973492621807, 6.185468819167943, 1.6837093971173658, 4.104228396783036, 
			2.145152240733299, 5.200237362413137, 2.0846692199783776, 2.1431878344350026, 
			2.314033022584484, 2.512653502452179, 4.292203829906607, 6.294838696026137, 
			2.707084807447703, 1.430079063200245, 3.139887731717959, 4.624382313637398, 
			2.1098013499095423, 3.9693834315834153, 2.9188493671206026, 1.7223877188894414, 
			4.239510344385939, 1.7027379387189656, 1.7409058342821222, 9.77116990578797, 
			3.8320864374919834, 2.855170140555734, 3.3985085530029173, 2.641720395511814, 
			3.154680421073023, 3.447364860997297, 4.339490497565596, 1.8618334598784556, 
			1.1871196806266353, 3.4322202888809064, 2.423130698685489, 4.0855931662787555, 
			1.111046762221245, 3.0836645479450713, 5.074876610552897, 2.8584761392149356, 
			3.775008945456973, 3.9831729173513204, 1.7957151298598286, 2.6276052888054044, 
			5.475886512190624, 3.427141822505616, 2.8913476032597134, 5.552587133534231, 
			5.980943663373489, 2.7670710768742226, 4.710760448075294, 2.376717698170292, 
			4.942802828102577, 4.898663307283397, 2.6791926869893503, 2.4743683782040673, 
			1.7379083377994877, 5.778130144567433, 7.094818535652332, 2.0388630666174765, 
			3.778256036350569, 2.0730543304536377, 2.1948457120426004, 3.361267582386127, 
			4.262946405770124, 5.964759356675802, 3.843708413984396, 3.4815545720306273, 
			8.026655051714712, 6.732224042552772, 1.4786422506253278, 3.3595162289560525, 
			5.051731271772762, 10.377136982838454, 1.5329362087999228, 6.88186935703012, 
			2.286756346074735, 3.5461388978254815, 3.930672254899223, 3.039962373875034, 
			3.209364172407533, 3.0381233335416438, 1.7884030890335403, 6.617270158127449, 
			4.765055349140552, 7.982463767392039, 8.764562911645587, 5.4131022764993135, 
			5.631570198072753, 3.7085584331780934, 1.5882618579464969, 6.8903268532947735, 
			7.892748258525167, 4.283236453001247, 5.302190056219344, 5.6158936064520155, 
			3.3825017688612884, 2.341364633783292, 5.929058349254989, 3.951106844682423, 
			1.8787506715063513, 8.770931877395235, 7.080499729496253, 2.968787917613602, 
			6.133155615519705, 4.605727698625243, 3.5212090189137006, 4.27232703005352, 
			1.8181271956714553, 1.211142471920218, 3.8362418637305398, 1.6897828694837669, 
			4.081067466294492, 4.733604465939572, 2.796815803783686, 3.5424652344145047, 
			0.9548600743010305, 2.270717485512143, 3.8501808440428533, 3.7517662603259647, 
			2.955181068605987, 5.147502087772008, 2.4467917467578144, 5.105007513097307, 
			8.408655228616226, 4.3939815716736295, 1.6886214201468253, 3.2675270705264676, 
			5.817156592237582, 3.0273104135176414, 3.7648099268073, 8.321357616729173, 
			6.922623016214075, 1.678742522381662, 2.631473336660425, 1.9769260252425105, 
			8.545130499348877, 5.606712381312641, 9.985899928272204, 7.655573497240365, 
			2.5269986968302978, 8.642277130729745, 3.817375807234058, 5.3054813697272545, 
			8.292051764966633, 4.4453842092352, 4.349003461844681, 6.000704722101477, 
			4.543551953871818, 5.733893386602141, 3.368815374000408, 1.143154630522852, 
			5.4985870723593875, 2.7030703855601064, 3.933416940118313, 9.64323039660896, 
			3.4603187156827, 7.691852031027733, 7.22790045250162, 4.393578726180066, 
			5.141171045603189, 8.133493023703888, 5.2583811234088245, 3.5462693005226638, 
			3.5068228519057336, 8.301287815488369, 4.3007910418782105, 6.511787388846305, 
			3.970946250515511, 3.362464817847712, 11.080639842918124, 8.068138598813995, 
			7.916480638467263, 5.12202392506206, 8.685405827800931, 3.609210640174943, 
			5.919116631928431, 9.953524458486692, 4.472235413408162, 5.318791897610934, 
			5.250499555443993, 10.195682092743063, 14.1482624675739, 12.384118606733972, 
			2.162023410780258, 8.37470190746658, 12.33084708058981, 3.1364199590757766, 
			5.542427971288236, 4.794615540504501, 4.725295110261525, 5.019005842251977, 
			6.110105031454436
			]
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

