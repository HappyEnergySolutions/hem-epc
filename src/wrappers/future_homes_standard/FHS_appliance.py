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
            self.annual_expected_gains = (self.annual_expected_uses * op_kWh 
                                          + standby_W * 
                                          (hours_per_day * days_per_year
                                            - self.annual_expected_uses * event_duration)
                                           / W_per_kW)\
                                         * gains_frac
            print(self.annual_expected_gains)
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
            
            Fappliance = ((sum(events) * self.op_kWh
                          + self.standby_W * 
                          (hours_per_day * days_per_year 
                           - sum(events) * self.event_duration)
                          / W_per_kW)\
                          * self.gains_frac)\
                          / self.annual_expected_gains
            print("fapp", Fappliance)
            #Fappliance = sum(events) / self.annual_expected_uses
            Fappliance = 1
            #need to convolve this schedule with duration?
            #or just return list of events
            gain_W_event = (W_per_kW / self.event_duration * self.op_kWh + self.standby_W)* self.gains_frac / Fappliance
            eventlist = []
            sched = [0 for x in range(len(flatprofile))]
            chek = 0
            for step, num_events in enumerate(events):
                startoffset = appliance_rng.random()
                for e in range(num_events):
                    startoffset += e * self.event_duration
                    #step will depend on timestep of flatprofile, always hourly so no adjustment
                    eventlist.append({"start": step + startoffset,
                                      "duration": self.event_duration,
                                      "gain_W": gain_W_event})
                    chek += gain_W_event * self.event_duration /1000
                    #create hourly profile by spreading events over a number of steps in the schedule
                    #depending on their length
                    convolution = 0.0
                    while convolution < self.event_duration:
                        segment = min(math.ceil(startoffset) - startoffset, self.event_duration - convolution)
                        sched[(step + math.floor(startoffset + convolution)) % len(sched)] += gain_W_event * segment
                        convolution += segment
            
            print("sched sum", sum(sched) /1000)
            for i,step in enumerate(sched):
                if step < gain_W_event:
                    sched[i] += self.standby_W * (1 - step / gain_W_event) / Fappliance
            print("sched sum", sum(sched) /1000)
            print(chek + (self.standby_W * 
                          (hours_per_day * days_per_year 
                           - sum(events) * self.event_duration)
                          / W_per_kW\
                          * self.gains_frac))
            return eventlist, sched
            #want the sum of the profiles to match the efus profile
            #determine for each appliance if use is uniform or or approx occupancy based?
            #guess even fridges use more around times they are opened regularly so all follow same profile for now