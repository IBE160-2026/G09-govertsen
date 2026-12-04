"""One injected clock (AD-9)."""

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Clock:
    fixed_today: date | None = None

    def today(self) -> date:
        return self.fixed_today or date.today()

    def now(self) -> datetime:
        return datetime.now()
