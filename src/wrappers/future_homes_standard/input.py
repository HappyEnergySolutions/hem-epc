from typing import Annotated

from pydantic import Field

from core.input import Input
from core.input import ColdWaterSourceType, ColdWaterSourceDetails
from core.input import General


class GeneralFHS(General):
    storeys_in_building: Annotated[int, Field(ge=1)]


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
