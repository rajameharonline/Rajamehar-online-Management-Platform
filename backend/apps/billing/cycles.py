"""Billing cycles (PRD §4.2 P0 "বিলিং সাইকেল (১ তারিখ বা অ্যাক্টিভেশন তারিখের ভিত্তিতে)").

A connection's cycle starts on its `billing_day` (1-28) every month and ends the day before the
next one; billing_day 1 = the calendar month. A cycle is keyed by the first day of the month it
starts in, which is what `Invoice.period_month` stores (one regular invoice per key).
"""

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Cycle:
    start: date
    end: date
    key: date  # Invoice.period_month

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


def _add_month(d: date) -> date:
    year, month = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return d.replace(year=year, month=month)  # billing_day <= 28, always valid


def cycle_starting(billing_day: int, key: date) -> Cycle:
    start = key.replace(day=billing_day)
    return Cycle(start, _add_month(start) - timedelta(days=1), key.replace(day=1))


def cycle_for(billing_day: int, day: date) -> Cycle:
    """The cycle that contains `day`."""
    key = day.replace(day=1)
    if day.day < billing_day:  # still in the cycle that started last month
        key = (key - timedelta(days=1)).replace(day=1)
    return cycle_starting(billing_day, key)


def first_billing_day(activation: date) -> int:
    """Billing day for BILLING_CYCLE=activation: the activation day; the 29th-31st (not in every
    month) roll to the 1st, so those customers get at most 3 unbilled days."""
    return activation.day if activation.day <= 28 else 1
