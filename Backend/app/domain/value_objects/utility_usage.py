"""UtilityUsage value object — calculates consumption from meter readings."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UtilityUsage:
    start_reading: float
    end_reading: float

    def __post_init__(self):
        if self.end_reading < self.start_reading:
            raise ValueError(
                f"end_reading ({self.end_reading}) cannot be less than "
                f"start_reading ({self.start_reading})"
            )

    @property
    def consumption(self) -> float:
        return self.end_reading - self.start_reading

    def cost(self, unit_price: float) -> float:
        return self.consumption * unit_price
