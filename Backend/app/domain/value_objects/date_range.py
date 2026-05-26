"""DateRange value object — immutable, supports overlap/contains/duration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DateRange:
    start: date
    end: date

    def __post_init__(self):
        if self.end <= self.start:
            raise ValueError(f"end ({self.end}) must be after start ({self.start})")

    @property
    def days(self) -> int:
        return (self.end - self.start).days

    @property
    def months(self) -> int:
        return (self.end.year - self.start.year) * 12 + (self.end.month - self.start.month)

    def contains(self, d: date) -> bool:
        return self.start <= d <= self.end

    def overlaps(self, other: DateRange) -> bool:
        return self.start < other.end and other.start < self.end

    def is_expired(self, as_of: date | None = None) -> bool:
        ref = as_of or date.today()
        return self.end < ref

    def days_until_end(self, as_of: date | None = None) -> int:
        ref = as_of or date.today()
        return (self.end - ref).days
