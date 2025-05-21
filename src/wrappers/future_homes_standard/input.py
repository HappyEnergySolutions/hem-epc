from pydantic import Field
from typing import Annotated

from core.input import Input
from core.input import ColdWaterSourceType, ColdWaterSourceDetails


class InputFHS(Input):
    """
    Version of the HEM inputs for the FHS wrapper.
    """

    # Modified fields from core.input.Input
    cold_water_source: Annotated[
        dict[ColdWaterSourceType, ColdWaterSourceDetails],
        Field(alias="ColdWaterSource", description="Requires specific keys for FHS wrapper"),
    ]
