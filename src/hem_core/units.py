#!/usr/bin/env python3

"""
This module contains common unit conversions for use by other modules.
"""

J_per_kWh = 3600000
kJ_per_kWh = 3600
J_per_kJ = 1000
W_per_kW = 1000
litres_per_cubic_metre = 1000
m3_per_s_to_l_per_min = 60000
minutes_per_hour = 60
seconds_per_minute = 60
seconds_per_hour = 3600
hours_per_day = 24
days_per_year = 365
days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
knots_per_m_per_sec = 1 / (1852 / 3600)
mm_per_m = 1000


def average_monthly_to_annual(list_monthly_averages: list[float]) -> float:
    if len(list_monthly_averages) != 12:
        raise ValueError("list_monthly_averages should have a length of 12")
    return sum(
        [
            month_ave * days_in_month[month_idx]
            for month_idx, month_ave in enumerate(list_monthly_averages)
        ]
    ) / sum(days_in_month)


def Celcius2Kelvin(temp_C: float | None, allow_none: bool = False):
    if temp_C is None:
        return None
    if temp_C < -273.15:
        raise ValueError(
            "temp_C should be greater than or equal to -273.15 (absolute zero on the Celsius scale)"
        )
    return temp_C + 273.15


def Kelvin2Celcius(temp_K: float | None, allow_none: bool = False) -> float | None:
    if temp_K is None:
        return None
    if temp_K < 0:
        raise ValueError(
            "temp_K should be greater than or equal to 0 (absolute zero on the Kelvin scale)"
        )
    return temp_K - 273.15


def convert_profile_to_daily(original_profile: list[float], timestep: float):
    """Convert profile from per-timestep figures to daily figures"""
    total_steps = len(original_profile)
    steps_per_day = int(hours_per_day / timestep)
    daily_profile = [
        sum(original_profile[i : i + steps_per_day]) for i in range(0, total_steps, steps_per_day)
    ]
    return daily_profile


def calculate_thermal_resistance_of_virtual_layer(
    u_value: float, thermal_resistance_floor_construction: float
) -> float:
    # Thermal properties of ground from BS EN ISO 13370:2017 Table 7
    # Use values for clay or silt (same as BR 443 and SAP 10)
    thermal_conductivity = 1.5  # in W/(m.K)

    # Calculate thermal resistance and heat capacity of fixed ground layer
    # using BS EN ISO 13370:2017
    thickness_ground_layer = 0.5  # in m. Specified in BS EN ISO 52016-1:2017 section 6.5.8.2

    # thermal resistance in (m2.K)/W
    r_gr = thickness_ground_layer / thermal_conductivity

    # Calculate thermal resistance of virtual layer using BS EN ISO 13370:2017 Equation (F1)
    r_si = 0.17  # ISO 6946 - internal surface resistance
    r_vi = (1.0 / u_value) - r_si - thermal_resistance_floor_construction - r_gr  # in m2.K/W
    # BS EN ISO 13370:2017 Table 2 validty interval r_vi > 0

    if r_vi <= 0:
        raise ValueError(
            "r_vi should be greater than zero. check u-value and thermal_resistance_floor_construction inputs for floors"
        )

    return r_vi
