from typing import Any

from pydantic.fields import FieldInfo
import pytest

from hem_core.input_output.output import OutputHotWaterSystems, OutputSummary


class TestOutputHotWaterSystems:
    @pytest.mark.parametrize(
        "field_name, field_info",
        [
            (field_name, field_info)
            for field_name, field_info in OutputHotWaterSystems.model_fields.items()
        ],
    )
    def test_all_fields_define_an_alias(self, field_name: str, field_info: FieldInfo):
        assert field_info.alias is not None, (
            f"All OutputHotWaterSystems field {field_name} must define an alias as the column heading for the output file"
        )


class TestOutputSummary:
    @pytest.mark.parametrize(
        "values, computed_field, expected",
        [
            (
                {
                    "total_floor_area": 100.0,
                    "space_heat_demand_total": 12_000.0,
                },
                "space_heat_demand_by_floor_area",
                120.0,
            ),
            (
                {
                    "total_floor_area": 50.0,
                    "space_heat_demand_total": 12_000.0,
                },
                "space_heat_demand_by_floor_area",
                240.0,
            ),
            (
                {
                    "total_floor_area": 85.0,
                    "space_heat_demand_total": 12_000.0,
                },
                "space_heat_demand_by_floor_area",
                pytest.approx(141.1764705882),
            ),
            (
                {
                    "total_floor_area": 100.0,
                    "space_cool_demand_total": 6_000.0,
                },
                "space_cool_demand_by_floor_area",
                60.0,
            ),
            (
                {
                    "total_floor_area": 50.0,
                    "space_cool_demand_total": 6_000.0,
                },
                "space_cool_demand_by_floor_area",
                120.0,
            ),
            (
                {
                    "total_floor_area": 85.0,
                    "space_cool_demand_total": 2_000.0,
                },
                "space_cool_demand_by_floor_area",
                pytest.approx(23.529411764705),
            ),
            (
                {
                    "total_floor_area": 100.0,
                    "delivered_energy": {
                        "total": {
                            "total": 20_000.0,
                            "_unmet_demand": 0.0,
                            "cooking": 3_000.0,
                            "lighting": 500.0,
                        },
                        "mains elec": {
                            "total": 20_000.0,
                            "_unmet_demand": 0.0,
                            "cooking": 1_000.0,
                            "lighting": 500.0,
                        },
                    },
                },
                "delivered_energy_by_floor_area",
                {
                    "total": {
                        "total": 200.0,
                        "_unmet_demand": 0.0,
                        "cooking": 30.0,
                        "lighting": 5.0,
                    },
                    "mains elec": {
                        "total": 200.0,
                        "_unmet_demand": 0.0,
                        "cooking": 10.0,
                        "lighting": 5.0,
                    },
                },
            ),
        ],
    )
    def test_computed_fields(self, values: dict[str, Any], computed_field: str, expected: float):
        output = OutputSummary.model_construct(
            **values
            # Use model-construct to avoid validation and defining all the unrelated fields for each test case.
        )
        assert getattr(output, computed_field) == expected, (
            f"OutputSummary computed field '{computed_field}' not as expected"
        )
