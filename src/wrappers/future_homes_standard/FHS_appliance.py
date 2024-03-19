import numpy as np
import math
#from core import project, schedule, units
from core.units import hours_per_day, days_per_year, W_per_kW

class FHS_appliance:
        #util unit might be 1, ie per dwelling, or N_occupants
        def __init__(self, 
                     util_unit, 
                     annual_use_per_unit, 
                     op_kWh, 
                     event_duration,
                     standby_W, 
                     gains_frac,
                     flatprofile,
                     seed = 37):
            self.seed = seed
            self.annual_expected_uses = util_unit * annual_use_per_unit
            #deduct durations of uses from standby power consumption (should only have small effect)
            self.annual_expected_demand = (self.annual_expected_uses * op_kWh 
                                          + standby_W * 
                                          (hours_per_day * days_per_year
                                            - self.annual_expected_uses * event_duration)
                                           / W_per_kW)
            print(self.annual_expected_demand)
            self.op_kWh = op_kWh
            self.event_duration = event_duration
            self.standby_W = standby_W
            self.gains_frac = gains_frac
            self.flatprofile = flatprofile
            self.eventlist, self.flatschedule = self.build_sched(flatprofile)
        def build_sched(self, flatprofile):
            #events = [appliance_rng.poisson(x * self.annual_expected_uses / 365)\
            #        for x in flatprofile]
            
            appliance_rng = np.random.default_rng(seed = [self.seed + x for x in range(len(flatprofile))])
            events = appliance_rng.poisson([(x * self.annual_expected_uses / days_per_year) for x in flatprofile], len(flatprofile))
            #adjustment in overall event size for random variation
            
            Fappliance = (sum(events) * self.op_kWh
                          + self.standby_W * 
                          (hours_per_day * days_per_year 
                           - sum(events) * self.event_duration)
                          / W_per_kW)\
                          / self.annual_expected_demand
            print("fapp", Fappliance)
            
            demand_W_event = (W_per_kW / self.event_duration * self.op_kWh) / Fappliance
            eventlist = []
            sched = [0 for x in range(len(flatprofile))]
            chek = 0
            for step, num_events in enumerate(events):
                startoffset = appliance_rng.random()
                for e in range(num_events):
                    
                    #step will depend on timestep of flatprofile, always hourly so no adjustment
                    eventlist.append({"start": step + startoffset,
                                      "duration": self.event_duration,
                                      "gain_W": demand_W_event})
                    chek += demand_W_event * self.event_duration /1000
                    #create hourly profile by spreading events over a number of steps in the schedule
                    #depending on their length
                    convolution = 0.0
                    while convolution < self.event_duration:
                        segment = min(math.ceil(startoffset) - startoffset, self.event_duration - convolution)
                        sched[(step + math.floor(startoffset + convolution)) % len(sched)] += demand_W_event * segment
                        convolution += segment
                    
                    startoffset += e * self.event_duration
                    
            print("sched sum", sum(sched) /1000)
            #add in standby power during any time the appliance is not being used
            for i,step in enumerate(sched):
                if step < demand_W_event:
                    sched[i] += self.standby_W / Fappliance * (1 - step / demand_W_event)
            print("sched sum", sum(sched) /1000)
            print(chek + (self.standby_W * 
                          (hours_per_day * days_per_year 
                           - sum(events) * self.event_duration) /Fappliance
                          / W_per_kW))
            #these values should both agree exactly with expected gain - minor disagreement? why?
            #maybe best avoided by calculating + applying the correction factor at the end instead of early
            return eventlist, sched
        