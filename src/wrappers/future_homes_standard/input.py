from enum import StrEnum
from typing import Annotated, Optional

from pydantic import Field, BaseModel, ConfigDict

from core.input import Input
from core.input import ColdWaterSourceType, ColdWaterSourceDetails
from core.input import General
from core.input import InfiltrationVentilation
from core.input import Zone


class HeatingControlType(StrEnum):
    SEPARATE_TIME_AND_TEMP_CONTROL = "SeparateTimeAndTempControl"
    SEPARATE_TEMP_CONTROL = "SeparateTempControl"


class SpaceHeatControlType(StrEnum):
    LIVINGROOM = "livingroom"
    RESTOFDWELLING = "restofdwelling"


class GeneralFHS(General):
    storeys_in_building: Annotated[int, Field(ge=1)]


class LightingBulbs(BaseModel):
    count: Annotated[int, Field(description="The number of bulbs present.", ge=0)]
    efficacy: float
    power: Annotated[float, Field(ge=0.0)]


class Lighting(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    efficacy: float
    bulbs: Optional[dict[str, LightingBulbs]] = None


class InfiltrationVentilationFHS(InfiltrationVentilation):
    noise_nuisance: bool


class ZoneFHS(Zone):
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
    general: Annotated[GeneralFHS, Field(alias="General")]
    cold_water_source: Annotated[
        dict[ColdWaterSourceType, ColdWaterSourceDetails],
        Field(alias="ColdWaterSource", description="Requires specific keys for FHS wrapper"),
    ]
    infiltration_ventilation: Annotated[
        InfiltrationVentilationFHS, Field(alias="InfiltrationVentilation")
    ]
    zone: Annotated[dict[str, ZoneFHS], Field(alias="Zone")]

    # New fields for the FHS wrapper only
    number_of_bedrooms: Annotated[Optional[int], Field(alias="NumberOfBedrooms", ge=0)] = None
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
