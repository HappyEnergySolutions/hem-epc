from abc import ABC, abstractmethod


class ColdWaterSourceBase(ABC):
    @abstractmethod
    def draw_off_water(self, volume_needed: float) -> list[tuple[float, float]]: ...

    @abstractmethod
    def get_temp_cold_water(self, volume_needed: float) -> list[tuple[float, float]]:
        """Return the cold water temperature for the current timestep and the volume drawn."""
        ...
