#!/usr/bin/env python3

'''
This script processes output files and produces a csv file
with results formated to populate the QA team phase 1 excel spreadsheet.
'''

import os 
import sys 
import csv 
import json

folderpath = os.path.abspath(sys.argv[1])
this_dir = os.getcwd()
csv_filepath = os.path.join(this_dir, 'core__results_QA_format.csv')


def month_summary(months,temp,opaque,transparent,ground,ZTC,ZTU,thermal_bridge,
                  inf,vent,solar,internal,heat_demand,heat_use,name):
    for month in months_start_end_timesteps.keys():
        if month == name:
            summary = ([temp[month]] + [opaque[month]] + [transparent[month]] + 
                        [ground[month]] + [ZTC[month]] + [ZTU[month]] + 
                        [thermal_bridge[month]] + [inf[month]] + [vent[month]] + 
                        [solar[month]] + [internal[month]] + 
                        [heat_demand[month]] + [heat_use[month]])
    return summary

def annual_summary(months,element):
    annual = 0
    for month in months_start_end_timesteps.keys():
        annual += element[month]
    
    return [annual]
    
#needed to deal with 1 zone models
def add_zones(zone1,zone2,row):
    if isinstance(zone1,list):
        tot = 0 + float(row[zone2])
    if isinstance(zone2,list):
        tot = 0 + float(row[zone1])
    else:
        tot = float(row[zone1]) + float(row[zone2])   
    return tot

total_data = []

for f in os.listdir(folderpath):
    if f.endswith('.json'):
        json_path= os.path.join(folderpath,f)
        with open(json_path) as json_file:
            project_dict = json.load(json_file)
        run_id = f.split('.')[0]
        results_folder= os.path.join(folderpath, run_id+'__results')
        total_filepath= os.path.join(results_folder, run_id+'__core__results.csv')
        results_filepath = os.path.join(results_folder, run_id+'__core__results_heat_balance_external_boundary.csv')

        
        zone1_volume = project_dict["Zone"]["zone 1"]["volume"]
        if "zone 2" in project_dict["Zone"]:
            zone2_volume = project_dict["Zone"]["zone 2"]["volume"]

        months_start_end_timesteps = {'JAN':(0,2*743),'FEB':(2*744,2*1415),
                                    'MAR':(2*1416,2*2159),'APR':(2*2160,2*2879),
                                    'MAY':(2*2880,2*3623),'JUN':(2*3624,2*4343),
                                    'JUL':(2*4344,2*5087),'AUG':(2*5088,2*5831),
                                    'SEP':(2*5832,2*6551),'OCT':(2*6552,2*7295),
                                    'NOV':(2*7296,2*8015),'DEC':(2*8016,2*8759)}

        monthly_average_internal_air_temp = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_space_heating_use = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_solar = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_internal = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_heating = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_thermal_bridge = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_ventilation = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_infiltration = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_opaque = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_transparent = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_ground = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_ZTC = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        monthly_ZTU = {'JAN':0,'FEB':0,'MAR':0,'APR':0,'MAY':0,
                                    'JUN':0,'JUL':0,'AUG':0,'SEP':0,'OCT':0,
                                    'NOV':0,'DEC':0}
        #default the column indexes
        zone1_solar_index = []
        zone1_internal_index = []
        zone1_heating_index = []
        zone1_ventilation_index = []
        zone1_infiltration_index = []
        zone1_thermal_bridge_index = []
        zone1_opaque_index = []
        zone1_transparent_index = []
        zone1_ground_index = []
        zone1_ZTC_index = []
        zone1_ZTU_index = []
        zone2_solar_index = []
        zone2_internal_index = []
        zone2_heating_index = []
        zone2_ventilation_index = []
        zone2_infiltration_index = []
        zone2_thermal_bridge_index = []
        zone2_opaque_index = []
        zone2_transparent_index = []
        zone2_ground_index = []
        zone2_ZTC_index = []
        zone2_ZTU_index = []
        cool_index = []
        cool_demand_index_1 = []
        cool_demand_index_2 = []
        int_temp_zone_1_index = []
        int_temp_zone_2_index = []
        unmet_index_1 = []
        unmet_index_2 = []
        space_heating_zone1_use_index = []
        space_heating_zone2_use_index = []
        dhw_use_index = []
        lighting_use_index = []
        ventilation_use_index = []
        cooking_use_index =[]
        appliances_use_index = []
        hp_auxiliary_index = []
        pipework_index=[]
        dhw_heat_source_index=[]
        dhw_demand_index=[]
        pv_index = []
        pv_index_1 = []
        
        cooling=[]
        space_heating = []
        dhw=[]
        lighting = []
        ventilation = []
        cooking = []
        appliances = []
        aux = []
        dhw_heat_source = []
        pipework = []
        dhw_demand = []
        unmet = []
        cooling_demand = []
        pv = []
        

        #read the heat balance results
        with open(results_filepath) as csvfile:
            csvReader = csv.reader(csvfile,delimiter=',')
            for _ in range(4):
                next(csvReader)
            for row in csvReader:

                for index, column in enumerate(row):
                    if column == 'zone 1: solar gains':
                        zone1_solar_index=index
                    elif column == 'zone 1: internal gains':
                        zone1_internal_index=index
                    elif column == 'zone 1: heating or cooling system gains':
                        zone1_heating_index = index
                    elif column == 'zone 1: thermal_bridges':
                        zone1_thermal_bridge_index = index
                    elif column == 'zone 1: ventilation':
                        zone1_ventilation_index = index
                    elif column == 'zone 1: infiltration':
                        zone1_infiltration_index = index
                    elif column == 'zone 1: opaque_fabric_ext':
                        zone1_opaque_index = index
                    elif column == 'zone 1: transparent_fabric_ext':
                        zone1_transparent_index = index
                    elif column == 'zone 1: ground_fabric_ext':
                        zone1_ground_index = index
                    elif column == 'zone 1: ZTC_fabric_ext':
                        zone1_ZTC_index = index
                    elif column == 'zone 1: ZTU_fabric_ext':
                        zone1_ZTU_index = index
                    elif column == 'zone 2: solar gains':
                        zone2_solar_index=index
                    elif column == 'zone 2: internal gains':
                        zone2_internal_index=index
                    elif column == 'zone 2: heating or cooling system gains':
                        zone2_heating_index = index
                    elif column == 'zone 2: thermal_bridges':
                        zone2_thermal_bridge_index = index
                    elif column == 'zone 2: ventilation':
                        zone2_ventilation_index = index
                    elif column == 'zone 2: infiltration':
                        zone2_infiltration_index = index
                    elif column == 'zone 2: opaque_fabric_ext':
                        zone2_opaque_index = index
                    elif column == 'zone 2: transparent_fabric_ext':
                        zone2_transparent_index = index
                    elif column == 'zone 2: ground_fabric_ext':
                        zone2_ground_index = index
                    elif column == 'zone 2: ZTC_fabric_ext':
                        zone2_ZTC_index = index
                    elif column == 'zone 2: ZTU_fabric_ext':
                        zone2_ZTU_index = index

                if row ==[]:
                    next(csvReader)
                elif row[0]=='Timestep':
                    title_row = row
                elif row[0]=='index':
                    unit_row = []
                else:
                    for month in months_start_end_timesteps.keys():
                        if (int(row[0])<=months_start_end_timesteps[month][1] 
                        and int(row[0])>=months_start_end_timesteps[month][0]):
                            monthly_solar[month]+=(add_zones(zone1_solar_index,
                                                   zone2_solar_index,row)) / 2000 #divide to convert from W to kWh
                            monthly_internal[month]+=(add_zones(zone1_internal_index,
                                                      zone2_internal_index,row)) / 2000
                            monthly_heating[month]+=(add_zones(zone1_heating_index,
                                                     zone2_heating_index,row)) / 2000
                            monthly_thermal_bridge[month]+=(add_zones(zone1_thermal_bridge_index,
                                                            zone2_thermal_bridge_index,row)) / 2000
                            monthly_ventilation[month]+=(add_zones(zone1_ventilation_index,
                                                         zone2_ventilation_index,row)) / 2000
                            monthly_infiltration[month]+=(add_zones(zone1_infiltration_index,
                                                          zone2_infiltration_index,row)) / 2000
                            monthly_opaque[month]+=(add_zones(zone1_opaque_index,
                                                    zone2_opaque_index,row)) / 2000
                            monthly_transparent[month]+=(add_zones(zone1_transparent_index,
                                                         zone2_transparent_index,row)) / 2000
                            monthly_ground[month]+=(add_zones(zone1_ground_index,
                                                    zone2_ground_index,row)) / 2000
                            monthly_ZTC[month]+=(add_zones(zone1_ZTC_index,
                                                 zone2_ZTC_index,row)) / 2000
                            monthly_ZTU[month]+=(add_zones(zone1_ZTU_index,
                                                 zone2_ZTU_index,row)) / 2000
                            

        #read the main results file 
        with open(total_filepath) as csvfile:
            csvReader = csv.reader(csvfile,delimiter=',')
            space_heating_zone1_use_index = 0
            space_heating_zone2_use_index = 0
            for row in csvReader:
                for index, column in enumerate(row):
                    if column == 'hp_space_heating: heating system zone 1':
                        space_heating_zone1_use_index = index
                    elif column == 'hp_space_heating: heating system zone 2':
                        space_heating_zone2_use_index = index
                    elif column == 'hp_water_heating':
                        dhw_use_index = index
                    elif column == 'lighting':
                        lighting_use_index = index
                    elif column == 'Ventilation system':
                        ventilation_use_index = index
                    elif column == 'Eleccooking':
                        cooking_use_index = index
                    elif column == 'appliances':
                        appliances_use_index = index
                    elif column == 'Internal air temp zone 1':
                        int_temp_zone_1_index=index
                    elif column == 'Internal air temp zone 2':
                        int_temp_zone_2_index=index
                    elif column == 'HeatPump_auxiliary: hp':
                        hp_auxiliary_index = index
                    elif column == 'Pipework losses':
                        pipework_index = index
                    elif column == 'Hot water energy demand incl pipework_loss':
                        dhw_heat_source_index = index
                    elif column == 'Hot water energy demand':
                        dhw_demand_index = index
                    elif column == '_unmet_demand total':
                        unmet_index_1 = index
                    elif column == 'Cooling system None':
                        cool_index = index
                    elif column == 'Space cool demand zone 1':
                        cool_demand_index_1 = index
                    elif column == 'Space cool demand zone 2':
                        cool_demand_index_2 = index
                    elif column == 'PV 1':
                        pv_index = index
                    elif column == 'PV 2':
                        pv_index_1 = index
                    elif column == 'Ductwork gains':
                        duct_index = index
                                    
                if row[0] == 'Timestep':
                    title_row = row
                elif row[0] == '[count]':
                    unit_row = []
                else:
                    if row[cool_index] == 'n/a':
                        cooling.append(0)
                    else:
                        cooling.append(float(row[cool_index]))
                    space_heating.append(add_zones(space_heating_zone1_use_index,
                                      space_heating_zone2_use_index,row))
                    dhw.append(float(row[dhw_use_index]))
                    lighting.append(float(row[lighting_use_index]))
                    ventilation.append(float(row[ventilation_use_index]))
                    cooking.append(float(row[cooking_use_index]))
                    appliances.append(float(row[appliances_use_index]))
                    aux.append(float(row[hp_auxiliary_index]))
                    dhw_heat_source.append(float(row[dhw_heat_source_index]))
                    pipework.append(float(row[pipework_index]))
                    dhw_demand.append(float(row[dhw_demand_index]))
                    unmet.append(float(row[unmet_index_1]))
                    cooling_demand.append(float(row[cool_index]))
                    #ductwork.append(duct)
                    pv.append(add_zones(pv_index,pv_index_1,row))
                    
                    #get monthly values
                    for month in months_start_end_timesteps.keys():
                        if (int(row[0])<=months_start_end_timesteps[month][1] and 
                           int(row[0])>=months_start_end_timesteps[month][0]):
                               if isinstance(int_temp_zone_2_index,list):
                                   monthly_average_internal_air_temp[month]+=float(row[int_temp_zone_1_index])
                               else:
                                   monthly_average_internal_air_temp[month]+=((float(row[int_temp_zone_1_index])*zone1_volume+
                                                                       float(row[int_temp_zone_2_index])*zone2_volume)
                                                                       /(zone1_volume+zone2_volume))
                               monthly_space_heating_use[month]+=(add_zones(space_heating_zone1_use_index,
                                                              space_heating_zone2_use_index,row))
            annual_temp=0
            for month in months_start_end_timesteps.keys():
                timesteps = (months_start_end_timesteps[month][1]-months_start_end_timesteps[month][0])
                monthly_average_internal_air_temp[month]=monthly_average_internal_air_temp[month] / timesteps
                annual_temp +=monthly_average_internal_air_temp[month]
            annual_mean_temp = [annual_temp/12]
            
            #summarise annual values
            total_space_heat=[sum(space_heating)]
            total_lighting=[sum(lighting)]
            total_ventilation=[sum(ventilation)]
            total_cooking=[sum(cooking)]
            total_appliances=[sum(appliances)]
            total_dhw=[sum(dhw)]
            total_aux=[sum(aux)]
            total_dhw_source=[sum(dhw_heat_source)]
            total_pipework=[sum(pipework)]
            total_dhw_demand=[sum(dhw_demand)]
            total_unmet = [sum(unmet)]
            total_cool_use = [sum(cooling)]
            total_cool_demand = [sum(cooling_demand)]
            #total_ductwork = [sum(ductwork)]
            total_pv = [sum(pv)]
            

        #summarise data into the annual and monthly rows
        jan = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"JAN")
        feb = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"FEB")
        mar = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"MAR")
        apr = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"APR")
        may = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"MAY")
        jun = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"JUN")
        jul = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"JUL")
        aug = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"AUG")
        sep = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"SEP")
        october = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"OCT")
        nov = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"NOV")
        dec = month_summary(months_start_end_timesteps.keys(),monthly_average_internal_air_temp,
                            monthly_opaque,monthly_transparent,monthly_ground,
                            monthly_ZTC,monthly_ZTU,monthly_thermal_bridge,
                            monthly_infiltration,monthly_ventilation,monthly_internal,
                            monthly_solar,monthly_heating,monthly_space_heating_use,"DEC")
                            
        annual_solar = annual_summary(months_start_end_timesteps.keys(),monthly_solar)
        annual_internal = annual_summary(months_start_end_timesteps.keys(),monthly_internal)
        annual_transparent = annual_summary(months_start_end_timesteps.keys(),monthly_transparent)
        annual_heating = annual_summary(months_start_end_timesteps.keys(),monthly_heating)
        annual_thermal_bridge = annual_summary(months_start_end_timesteps.keys(),monthly_thermal_bridge)
        annual_infiltration = annual_summary(months_start_end_timesteps.keys(),monthly_infiltration)
        annual_ventilation = annual_summary(months_start_end_timesteps.keys(),monthly_ventilation)
        annual_opaque = annual_summary(months_start_end_timesteps.keys(),monthly_opaque)
        annual_transparent = annual_summary(months_start_end_timesteps.keys(),monthly_transparent)
        annual_ground = annual_summary(months_start_end_timesteps.keys(),monthly_ground)
        annual_ZTC = annual_summary(months_start_end_timesteps.keys(),monthly_ZTC)
        annual_ZTU = annual_summary(months_start_end_timesteps.keys(),monthly_ZTU)

        annual_heat= (annual_mean_temp + annual_opaque + annual_transparent + 
                      annual_ground + annual_ZTC + annual_ZTU + annual_thermal_bridge + 
                      annual_infiltration + annual_ventilation + annual_solar + 
                      annual_internal + annual_heating + total_space_heat + 
                      total_unmet + [''])
                      
        annual_dhw = (total_pipework + [0] + total_dhw_source + 
                      total_dhw_demand + total_dhw + [''])
        annual_cool = ([0] + total_cool_demand + total_cool_use + [''])
        annual_other = (total_ventilation + total_aux + total_appliances + 
                        total_cooking + total_lighting + [''])
        annual_duct = ([0] + [0] + [''])
        annual_pv = (total_pv + [''] + [''] + [''] + ['']) 
        annual_data = (annual_heat + annual_dhw + annual_cool + annual_other + 
                       annual_duct + annual_pv)
        monthly_data = (jan + feb + mar +apr + may + jun + jul + aug 
                        + sep + october + nov + dec)
                        
        total_data.append([run_id] + annual_data + monthly_data)


        results_row = ['Run_id','Mean Internal Temperature','Opaque Fabric Element Losses',
                    'Transparent Fabric Element Losses','Ground Fabric Element Losses',
                    'Thermally Controlled Element Losses','Non-Thermally Controlled Element Losses',
                    'Thermal Bridge Losses','Infiltration Losses','Ventilation Losses','Solar Gains',
                    'Internal Gains','Space Heating Demand','Space Heating Energy Use','Unmet Demand',
                    '','Distribution Losses','Primary Pipework Losses', 'Heat Source Output','DHW Demand',
                    'Total DHW Energy Use','','Window Hours Open','Space Cooling Demand','Space Cooling Use',
                    '','Ventilation System','Space/DHW Pumping Energy','Appliances','Cooking','Lighting','',
                    'Ductwork','','','PV Generation','','','','']

        monthly_row = ['Mean Internal Temperature','Opaque Fabric Element Losses',
                    'Transparent Fabric Element Losses','Ground Fabric Element Losses',
                    'Thermally Controlled Element Losses','Non-Thermally Controlled Element Losses',
                    'Thermal Bridge Losses','Infiltration Losses','Ventilation Losses','Solar Gains',
                    'Internal Gains','Space Heating Demand','Space Heating Energy Use']

        title_row = results_row + monthly_row*12

with open(csv_filepath, mode='w') as csvfile:
    csvWriter = csv.writer(csvfile)
    csvWriter.writerow(title_row)
    for data in total_data:
        csvWriter.writerow(data)
