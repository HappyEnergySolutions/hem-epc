from abc import ABC
from enum import StrEnum
from typing import Annotated, Optional, Literal, Union

from pydantic import Field, BaseModel, ConfigDict

from core.input import (
    Input,
    ColdWaterSource,
    InfiltrationVentilation,
    Zone,
    MechanicalVentilation,
    ApplianceGains,
    ApplianceLoadShifting,
    ScheduleForDouble,
    BuildingElementOpaque,
    BuildingElementTransparent,
    BuildingElementGround,
    BuildingElementAdjacentConditionedSpace,
    BuildingElementAdjacentUnconditionedSpace_Simple,
    MassDistributionClass,
    WindowShading,
    SpaceCoolSystem,
    SpaceHeatSystemInstantElectricHeater,
    SpaceHeatSystemElectricStorageHeater,
    SpaceHeatSystemWetDistribution,
    SpaceHeatSystemWarmAir,
    ThermalBridgingLinear,
)

class EnergySupplyType(StrEnum):
    MAINS_ELECTRIC = "mains elec"
    MAINS_GAS = "mains gas"


class HeatingControlType(StrEnum):
    SEPARATE_TIME_AND_TEMP_CONTROL = "SeparateTimeAndTempControl"
    SEPARATE_TEMP_CONTROL = "SeparateTempControl"


class SpaceHeatControlType(StrEnum):
    LIVINGROOM = "livingroom"
    RESTOFDWELLING = "restofdwelling"
    

class BuildType(StrEnum):
    HOUSE = "house"
    FLAT = "flat"
    

class General(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    build_type: BuildType
    storeys_in_building: Annotated[int, Field(ge=1)]


class LoadShifting(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    priority: int
    max_shift_hrs: int
    demand_limit_weighted: int
    weight: Literal["Tariff"]


class Tariff(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    schedule: ScheduleForDouble


class Appliance(BaseModel, ABC):
    model_config = ConfigDict(
        extra="forbid",
    )

    loadshifting: Optional[LoadShifting] = None


class ApplianceEnergyPerCycle(Appliance, ABC):
    kWh_per_cycle: float


class ApplianceEnergyPer100Cycle(Appliance, ABC):
    kWh_per_100cycle: float


class ApplianceEnergyPerAnnum(Appliance):
    kWh_per_annum: float


class ApplianceGainsFHS(ApplianceGains):
    type: Optional[str] = None
    loadshifting: Optional[LoadShifting] = None


class BuildingElementOpaqueFHS(BuildingElementOpaque):
    """FHS-specific version of BuildingElementOpaque with additional fields"""
    is_external_door: Optional[bool] = None


class BuildingElementTransparentFHS(BuildingElementTransparent):
    """FHS-specific version of BuildingElementTransparent with additional fields"""
    security_risk: Optional[bool] = None


BuildingElementFHS = Annotated[
    Union[
        BuildingElementOpaqueFHS,  # Use FHS version here
        BuildingElementTransparentFHS,
        BuildingElementGround,
        BuildingElementAdjacentConditionedSpace,
        BuildingElementAdjacentUnconditionedSpace_Simple,
    ],
    Field(discriminator="type"),
]


class ClothesDrying(ApplianceEnergyPer100Cycle):
    kg_load: float


class ClothesWashing(ApplianceEnergyPer100Cycle):
    kg_load: float


class CombustionAirSupplySituation(StrEnum):
    ROOM_AIR = "room_air"
    OUTSIDE = "outside"


class CombustionApplianceType(StrEnum):
    OPEN_FIREPLACE = "open_fireplace"
    CLOSED_WITH_FAN = "closed_with_fan"
    OPEN_GAS_FLUE_BALANCER = "open_gas_flue_balancer"
    OPEN_GAS_KITCHEN_STOVE = "open_gas_kitchen_stove"
    OPEN_GAS_FIRE = "open_gas_fire"
    CLOSED_FIRE = "closed_fire"


class CombustionFuelType(StrEnum):
    WOOD = "wood"
    GAS = "gas"
    OIL = "oil"
    COAL = "coal"


class FlueGasExhaustSituation(StrEnum):
    INTO_ROOM = "into_room"
    INTO_SEPARATE_DUCT = "into_separate_duct"
    INTO_MECH_VENT = "into_mech_vent"


class CombustionAppliance(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    appliance_type: CombustionApplianceType
    exhaust_situation: FlueGasExhaustSituation
    fuel_type: CombustionFuelType
    supply_situation: CombustionAirSupplySituation


class Dishwasher(ApplianceEnergyPer100Cycle): ...


class Fridge(ApplianceEnergyPerAnnum): ...


class FridgeFreezer(ApplianceEnergyPerAnnum): ...


class Freezer(ApplianceEnergyPerAnnum): ...


class Hobs(ApplianceEnergyPerCycle):
    energy_supply: Annotated[EnergySupplyType, Field(alias="Energysupply")]


class Kettle(ApplianceEnergyPerCycle): ...


class Microwave(ApplianceEnergyPerCycle): ...


class Oven(ApplianceEnergyPerCycle):
    energy_supply: Annotated[EnergySupplyType, Field(alias="Energysupply")]


T_APPLIANCE_LITERALS = Literal["Default", "Not Installed"]
APPLIANCE_NOT_INSTALLED = "Not Installed"


class Appliances(BaseModel):
    """
    The keys of this object match with the ApplianceKey enum.
    Each appliance type is determined by its key.
    "Lighting" is not included in the FHS applianced mapping.
    """

    model_config = ConfigDict(
        extra="forbid",
    )

    clothes_drying: Annotated[
        Union[ClothesDrying, T_APPLIANCE_LITERALS],
        Field(alias="Clothes_drying"),
    ] = APPLIANCE_NOT_INSTALLED
    clothes_washing: Annotated[
        Union[ClothesWashing, T_APPLIANCE_LITERALS],
        Field(alias="Clothes_washing"),
    ] = APPLIANCE_NOT_INSTALLED
    dishwasher: Annotated[
        Union[Dishwasher, T_APPLIANCE_LITERALS],
        Field(alias="Dishwasher"),
    ] = APPLIANCE_NOT_INSTALLED
    fridge: Annotated[Union[Fridge, T_APPLIANCE_LITERALS], Field(alias="Fridge")] = (
        APPLIANCE_NOT_INSTALLED
    )
    fridge_freezer: Annotated[
        Union[FridgeFreezer, T_APPLIANCE_LITERALS],
        Field(alias="Fridge-Freezer"),
    ] = APPLIANCE_NOT_INSTALLED
    freezer: Annotated[Union[Freezer, T_APPLIANCE_LITERALS], Field(alias="Freezer")] = (
        APPLIANCE_NOT_INSTALLED
    )
    hobs: Annotated[Union[Hobs, T_APPLIANCE_LITERALS], Field(alias="Hobs")] = (
        APPLIANCE_NOT_INSTALLED
    )
    kettle: Annotated[Union[Kettle, T_APPLIANCE_LITERALS], Field(alias="Kettle")] = (
        APPLIANCE_NOT_INSTALLED
    )
    microwave: Annotated[
        Union[Microwave, T_APPLIANCE_LITERALS],
        Field(alias="Microwave"),
    ] = APPLIANCE_NOT_INSTALLED
    otherdevices: Annotated[
        Union[ApplianceEnergyPerAnnum, T_APPLIANCE_LITERALS],
        Field(alias="Otherdevices"),
    ] = APPLIANCE_NOT_INSTALLED
    oven: Annotated[Union[Oven, T_APPLIANCE_LITERALS], Field(alias="Oven")] = (
        APPLIANCE_NOT_INSTALLED
    )


class LightingBulbs(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    count: Annotated[int, Field(description="The number of bulbs present.", ge=0)]
    efficacy: float
    power: Annotated[float, Field(ge=0.0)]


class Lighting(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    efficacy: float
    bulbs: Optional[dict[str, LightingBulbs]] = None


class MechanicalVentilationFHS(MechanicalVentilation):
    # Add the FHS-specific field that's not in core
    measured_air_flow_rate: Optional[float] = None
    measured_fan_power: Optional[float] = None

class InfiltrationVentilationFHS(InfiltrationVentilation):
    noise_nuisance: bool
    
    # Override to use FHS-specific MechanicalVentilation
    mechanical_ventilation: Annotated[
        Optional[dict[str, MechanicalVentilationFHS]], Field(alias="MechanicalVentilation")
    ] = None

    # Add CombustionAppliances as optional field (only exists in FHS wrapper)
    combustion_appliances: Annotated[
        Optional[dict[str, CombustionAppliance]], 
        Field(alias="CombustionAppliances", default_factory=dict)
    ] = {}


class SpaceCoolSystemFHS(SpaceCoolSystem):
    """FHS-specific version of SpaceCoolSystem with additional fields"""
    advanced_start: Optional[float] = None
    temp_setback: Optional[float] = None

class SpaceHeatSystemInstantElectricHeaterFHS(SpaceHeatSystemInstantElectricHeater):
    """FHS-specific version of SpaceHeatSystemInstantElectricHeater with additional fields"""
    advanced_start: Optional[float] = None
    temp_setback: Optional[float] = None


class SpaceHeatSystemWarmAirFHS(SpaceHeatSystemWarmAir):
    """FHS-specific version of SpaceHeatSystemWarmAir with additional fields"""
    advanced_start: Optional[float] = None
    temp_setback: Optional[float] = None


class SpaceHeatSystemWetDistributionFHS(SpaceHeatSystemWetDistribution):
    """FHS-specific version of SpaceHeatSystemWetDistribution with additional fields"""
    advanced_start: Optional[float] = None
    temp_setback: Optional[float] = None


SpaceHeatSystemFHS = Annotated[
    Union[
        SpaceHeatSystemInstantElectricHeaterFHS,  # Use FHS version here
        SpaceHeatSystemElectricStorageHeater,
        SpaceHeatSystemWetDistributionFHS,
        SpaceHeatSystemWarmAirFHS,
    ],
    Field(discriminator="type"),
]


class ThermalBridgingLinearFHS(ThermalBridgingLinear):
    """FHS-specific version of ThermalBridgingLinear with additional fields"""
    junction_type: Optional[str] = None


class WaterHeatingSchedule(StrEnum):
    ALL_DAY = "AllDay"
    HEATING_HOURS = "HeatingHours"


class ZoneFHS(Zone):
    building_element: Annotated[dict[str, BuildingElementFHS], Field(alias="BuildingElement")]
       
    space_heat_control: Annotated[
        Optional[SpaceHeatControlType], Field(alias="SpaceHeatControl")
        # TODO Not technically required by existing code, but should be
    ] = None
    lighting: Annotated[Lighting, Field(alias="Lighting")]

class InputFHS(Input):
    """
    Version of the HEM inputs for the FHS wrapper.
    """

    # Modified fields from core.input.Input
    appliances: Annotated[
        Appliances,
        Field(
            alias="Appliances",
        ),
    ]
    appliance_gains: Annotated[
        Optional[dict[str, ApplianceGainsFHS]], Field(alias="ApplianceGains")
    ] = None
    cold_water_source: Annotated[  # type: ignore[IncompatibleVariableOverride]
        dict[str, ColdWaterSource],
        Field(alias="ColdWaterSource", description="Requires specific keys for FHS wrapper"),
    ]
    infiltration_ventilation: Annotated[  # type: ignore[IncompatibleVariableOverride]
        InfiltrationVentilationFHS, Field(alias="InfiltrationVentilation")
    ]
    zone: Annotated[dict[str, ZoneFHS], Field(alias="Zone")]  # type: ignore[IncompatibleVariableOverride]

    # New fields for the FHS wrapper only
    general: Annotated[General, Field(alias="General")]  # type: ignore[IncompatibleVariableOverride]
    number_of_bedrooms: Annotated[Optional[int], Field(alias="NumberOfBedrooms", ge=0)] = None
    number_of_wet_rooms: Annotated[Optional[int], Field(alias="NumberOfWetRooms", ge=0)] = None
    part_gcompliance: Annotated[Optional[bool], Field(alias="PartGcompliance")] = None
    part_o_active_cooling_required: Annotated[
        Optional[bool], Field(alias="PartO_active_cooling_required")
    ] = None
    ground_floor_area: Annotated[
        Optional[float],
        Field(
            alias="GroundFloorArea",
            description="For a house, the area of the ground floor (unit: m²)",
        ),
    ] = None
    heating_control_type: Annotated[
        Optional[HeatingControlType], Field(alias="HeatingControlType")
    ] = None
    water_heat_sched_default: Annotated[
        Optional[WaterHeatingSchedule], Field(alias="WaterHeatSchedDefault")
    ] = None
    tariff: Annotated[Optional[Tariff], Field(alias="Tariff")] = None
    space_cool_system: Annotated[
        Optional[dict[str, SpaceCoolSystemFHS]], Field(alias="SpaceCoolSystem")
    ] = None
    space_heat_system: Annotated[
        Optional[dict[str, SpaceHeatSystemFHS]], Field(alias="SpaceHeatSystem")
    ] = None
    thermal_bridging_linear: Annotated[
        Optional[dict[str, ThermalBridgingLinearFHS]], Field(alias="ThermalBridgingLinear")
    ] = None
    
    