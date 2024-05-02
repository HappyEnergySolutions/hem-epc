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
            self.__total_power_supply = self.__total_power_supply()
            
            
        def build_sched(self, flatprofile):
            appliance_rng = np.random.default_rng(seed = [self.seed + x for x in range(len(flatprofile) + math.ceil(self.annual_expected_uses))])
            events = appliance_rng.poisson([(x * self.annual_expected_uses / days_per_year) for x in flatprofile], len(flatprofile))
            num_events = sum(events)
            eventsizedeviations = appliance_rng.normal(0, self.duration_std_dev, num_events)
            
            for i, dev in enumerate(eventsizedeviations):
                if dev < -1:
                    #seeded random variation in event length cannot be negative.
                    #TODO - switch to Gamma distribution?
                    eventsizedeviations[i] = max(appliance_rng.normal(0, self.duration_std_dev), -1)
            
            norm_events = num_events + sum(eventsizedeviations)
            #adjustment in overall event size for random variation
            Fappliance = (norm_events * self.op_kWh
                          + self.standby_W * 
                          (hours_per_day * days_per_year - norm_events * self.event_duration)
                          / W_per_kW)\
                          / self.annual_expected_demand
            
            #todo - should we be modifying the duration instead as with HW?
            expected_demand_W_event = self.op_kWh * W_per_kW / self.event_duration / Fappliance
            standby_adjusted = self.standby_W / Fappliance
            self.standby_W = standby_adjusted
            eventlist = []
            sched = [standby_adjusted for x in range(len(flatprofile))]
            
            eventcount = 0
            for step, num_events_in_step in enumerate(events):
                startoffset = appliance_rng.random()
                for e in range(num_events_in_step):
                    demand_W_event = expected_demand_W_event
                    duration = self.event_duration * (1 + eventsizedeviations[eventcount])
                    eventcount+=1
                    #step will depend on timestep of flatprofile, always hourly so no adjustment
                    eventlist.append({"start": step + startoffset,
                                      "duration": duration,
                                      "demand_W": demand_W_event})
                    startoffset += e * duration
            
            return eventlist, sched
        
        def __total_power_supply(self):
            #initialize list with standby power on all timesteps
            total_power_supply = [self.__standby_W for x in range(len(self.flatprofile))]
            #todo - this loop could be adapted to only add events within a particular window
            #in order to implement load shifting
            #we need an time series telling us the peak hours (ie 7 hour tariff?)
            #and to be aware of the other demand present in the dwelling at a given timestep
            #and then if the demand of a particular appliance event would put us over a limit, shift the load?
            
            
            
            for eventdict in self.eventlist:
                self.event_to_schedule(eventdict, total_power_supply)
            return total_power_supply
        
        def event_to_schedule(self, eventdict, total_power_supply, start_shift = 0):
            
            self.__time_series_step = 365 * 24 / len(self.flatprofile)
            demand_W_event = eventdict["demand_W"]
            start = eventdict["start"] + start_shift
            duration = eventdict["duration"]
            startoffset = start % self.__time_series_step
            
            #if the event overruns the end of the timestep it starts in,
            #power needs to be allocated to two (or more) timesteps
            #according to the length of time within each timestep the appliance is being used for
            integralx = 0.0
            while integralx < duration:
                segment = min(self.__time_series_step - startoffset, duration - integralx)
                idx = math.floor((start + integralx) 
                             / self.__time_series_step)\
                            % len(total_power_supply)
                #subtract standby power from the added event power
                #as it is already accounted for when the list is initialised
                total_power_supply[idx] += (demand_W_event - self.__standby_power) * segment
                integralx += segment
            