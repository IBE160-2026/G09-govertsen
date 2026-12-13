"""One injected clock (AD-9)."""

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Clock:
    fixed_today: date | None = None
    fixed_now: datetime | None = None  # e.g. the seed's export time; None is the real time

    def today(self) -> date:
        return self.fixed_today or date.today()

    def now(self) -> datetime:
        return self.fixed_now or datetime.now()
