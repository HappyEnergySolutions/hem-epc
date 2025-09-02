from abc import ABC, abstractmethod


class HeatSourceBase(ABC):
    @abstractmethod
    def energy_output_max(self, *args, **kwargs) -> float:
        """Calculates the maximum energy output of the heat source."""
        ...

    @abstractmethod
    def setpnt(self) -> tuple[float | None, float | None]:
        """Get the setpoint temperature of the heat source."""
        ...

    @abstractmethod
    def demand_energy(self, *args, **kwargs) -> float:
        """Calculate energy demand for the heat source."""
        ...
