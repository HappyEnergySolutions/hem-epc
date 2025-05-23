import json
from pathlib import Path
from typing import Any

import pydantic
import pytest

from core.input import ColdWaterSourceType, Input, WasteWaterHeatRecoverySystemType


def test_demo_file(demo_file_core: Path):
    with open(demo_file_core) as file:
        Input.model_validate_json(file.read())


@pytest.fixture(scope="session")
def valid_json(single_demo_file_core: Path) -> str:
    with open(single_demo_file_core) as file:
        return file.read()


@pytest.fixture(scope="function")
def valid_input_dict(valid_json: str):
    return json.loads(valid_json)


@pytest.fixture(scope="function")
def valid_input(valid_json: str):
    return Input.model_validate_json(valid_json)


class TestInput:
    @pytest.mark.parametrize(
        "field_values, expected_valid",
        [
            ({}, True),
            ({"WWHRS": None, "HotWaterDemand": {}}, True),
            # InstantElecShower doesn't have heat recovery, shouldn't trigger validation even if Input.WWHRS is defined.
            (
                {
                    "WWHRS": {
                        "WWHRS1": {
                            "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                            "efficiencies": [1.0],
                            "electrical_consumption": 1.0,
                            "flow_rates": [1.0],
                            "type": WasteWaterHeatRecoverySystemType.INSTANTANEOUS_SYSTEM_A,
                            "utilisation_factor": 1.0,
                        }
                    },
                    "HotWaterDemand": {
                        "Shower": {
                            "Shower1": {
                                "type": "InstantElecShower",
                                "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                                "EnergySupply": "mains elec",
                                "rated_power": 11,
                            },
                        },
                    },
                },
                True,
            ),
            # Valid mixer shower without WWHRS
            (
                {
                    "WWHRS": {
                        "WWHRS1": {
                            "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                            "efficiencies": [1.0],
                            "electrical_consumption": 1.0,
                            "flow_rates": [1.0],
                            "type": WasteWaterHeatRecoverySystemType.INSTANTANEOUS_SYSTEM_A,
                            "utilisation_factor": 1.0,
                        }
                    },
                    "HotWaterDemand": {
                        "Shower": {
                            "Shower1": {
                                "type": "MixerShower",
                                "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                                "flowrate": 15,
                                "WWHRS": None,
                            },
                        },
                    },
                },
                True,
            ),
            # Valid mixer shower with WWHRS
            (
                {
                    "WWHRS": {
                        "WWHRS1": {
                            "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                            "efficiencies": [1.0],
                            "electrical_consumption": 1.0,
                            "flow_rates": [1.0],
                            "type": WasteWaterHeatRecoverySystemType.INSTANTANEOUS_SYSTEM_A,
                            "utilisation_factor": 1.0,
                        }
                    },
                    "HotWaterDemand": {
                        "Shower": {
                            "Shower1": {
                                "type": "MixerShower",
                                "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                                "flowrate": 15,
                                "WWHRS": "WWHRS1",
                            },
                        },
                    },
                },
                True,
            ),
            # Invalid mixer shower with unknown WWHRS
            (
                {
                    "WWHRS": {
                        "WWHRS1": {
                            "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                            "efficiencies": [1.0],
                            "electrical_consumption": 1.0,
                            "flow_rates": [1.0],
                            "type": WasteWaterHeatRecoverySystemType.INSTANTANEOUS_SYSTEM_A,
                            "utilisation_factor": 1.0,
                        }
                    },
                    "HotWaterDemand": {
                        "Shower": {
                            "Shower1": {
                                "type": "MixerShower",
                                "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                                "flowrate": 15,
                                "WWHRS": "WWHRS1",
                            },
                            "Shower2": {
                                "type": "MixerShower",
                                "ColdWaterSource": ColdWaterSourceType.MAINS_WATER,
                                "flowrate": 15,
                                "WWHRS": "WWHRS2",
                            },
                        },
                    },
                },
                False,
            ),
        ],
    )
    def test_validate_shower_waste_water_heat_recovery_systems(
        self, field_values: dict[str, Any], expected_valid: bool, valid_input_dict: dict[str, Any]
    ):
        modified_input = valid_input_dict | field_values
        if expected_valid:
            validated_input = Input.model_validate(modified_input)
            assert isinstance(validated_input, Input)
        else:
            with pytest.raises(pydantic.ValidationError, match="WWHRS value '.*' not found"):
                Input.model_validate(modified_input)
