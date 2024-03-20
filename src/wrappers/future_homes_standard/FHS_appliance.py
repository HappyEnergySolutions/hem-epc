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
                     seed = 37,
                     duration_std_dev = 0):
            self.seed = seed
            self.duration_std_dev = duration_std_dev
            self.annual_expected_uses = util_unit * annual_use_per_unit
            #deduct durations of uses from standby power consumption (should only have small effect)
            self.annual_expected_demand = (self.annual_expected_uses * op_kWh 
                                          + standby_W * 
                                          (hours_per_day * days_per_year
                                            - self.annual_expected_uses * event_duration)
                                           / W_per_kW)
            self.op_kWh = op_kWh
            self.event_duration = event_duration
            self.standby_W = standby_W
            self.gains_frac = gains_frac
            self.flatprofile = flatprofile
            self.eventlist, self.flatschedule = self.build_sched(flatprofile)
            
        def build_sched(self, flatprofile):
            #events = [appliance_rng.poisson(x * self.annual_expected_uses / 365)\
            #        for x in flatprofile]
            
            appliance_rng = np.random.default_rng(seed = [self.seed + x for x in range(len(flatprofile) + math.ceil(self.annual_expected_uses))])
            events = appliance_rng.poisson([(x * self.annual_expected_uses / days_per_year) for x in flatprofile], len(flatprofile))
            num_events = sum(events)
            eventsizedeviations = appliance_rng.normal(0, self.duration_std_dev, num_events)
            norm_events = num_events + sum(eventsizedeviations)
            print(num_events, norm_events)
            
            #adjustment in overall event size for random variation
            Fappliance = (norm_events * self.op_kWh
                          + self.standby_W * 
                          (hours_per_day * days_per_year 
                           - num_events * self.event_duration)
                          / W_per_kW)\
                          / self.annual_expected_demand
            
            expected_demand_W_event = (W_per_kW / self.event_duration * self.op_kWh) / Fappliance
            eventlist = []
            sched = [0 for x in range(len(flatprofile))]
            check = 0
            
            eventcount = 0
            for step, num_events in enumerate(events):
                startoffset = appliance_rng.random()
                for e in range(num_events):
                    #random variation in event length
                    demand_W_event = expected_demand_W_event
                    duration = self.event_duration * (1 + eventsizedeviations[eventcount])
                    eventcount+=1
                    #step will depend on timestep of flatprofile, always hourly so no adjustment
                    eventlist.append({"start": step + startoffset,
                                      "duration": duration,
                                      "gain_W": demand_W_event})
                    check += demand_W_event * duration /1000
                    #create hourly profile by spreading events over a number of steps in the schedule
                    #depending on their length
                    convolution = 0.0
                    while convolution < duration:
                        segment = min(math.ceil(startoffset) - startoffset, duration - convolution)
                        sched[(step + math.floor(startoffset + convolution)) % len(sched)] += demand_W_event * segment
                        convolution += segment
                    
                    startoffset += e * duration
                    
            #add in standby power during any time the appliance is not being used
            for i,step in enumerate(sched):
                if step < expected_demand_W_event:
                    sched[i] += self.standby_W / Fappliance * (1 - step / expected_demand_W_event)

            #these values should both agree exactly with expected gain - minor disagreement? why?
            #maybe best avoided by calculating + applying the correction factor at the end instead of early
            return eventlist, sched
        