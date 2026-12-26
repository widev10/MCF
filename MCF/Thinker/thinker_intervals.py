"""Interval values and minimized interval-set operations."""

from math import isfinite, isnan
from typing import Iterable, Iterator, Sequence


class Interval:
    """A nonnegative cost interval."""

    __slots__ = ("_lower", "_upper")

    def __init__(self, lower: float, upper: float):
        _validate_interval_bounds(lower, upper)
        object.__setattr__(self, "_lower", float(lower))
        object.__setattr__(self, "_upper", float(upper))

    @property
    def lower(self) -> float:
        return self._lower

    @property
    def upper(self) -> float:
        return self._upper

    def __setattr__(self, name, value):
        raise AttributeError("Interval values are immutable.")

    def __add__(self, other: "Interval") -> "Interval":
        if not isinstance(other, Interval):
            return NotImplemented
        return Interval(self.lower + other.lower, self.upper + other.upper)

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Interval)
            and self.lower == other.lower
            and self.upper == other.upper
        )

    def __lt__(self, other: "Interval") -> bool:
        if not isinstance(other, Interval):
            return NotImplemented
        return (self.lower, self.upper) < (other.lower, other.upper)

    def __hash__(self) -> int:
        return hash((self.lower, self.upper))

    def __repr__(self) -> str:
        return f"Interval(lower={self.lower!r}, upper={self.upper!r})"


def _validate_interval_bounds(lower: float, upper: float) -> None:
    for bound in (lower, upper):
        if not isinstance(bound, (int, float)) or isinstance(bound, bool):
            raise ValueError("Interval bounds must be numeric.")
        if isnan(bound):
            raise ValueError("Interval bounds cannot be NaN.")
    if not isfinite(lower) or lower < 0:
        raise ValueError("The lower bound must be finite and nonnegative.")
    if upper < lower or upper == float("-inf"):
        raise ValueError("The upper bound must be at least the lower bound.")


def _normalize_candidates(
    intervals: Iterable[Interval | Sequence[float]] | Interval,
) -> list[Interval]:
    if isinstance(intervals, Interval):
        return [intervals]
    candidates = list(intervals)
    if _is_interval_pair(candidates):
        candidates = [candidates]
    return [
        candidate
        if isinstance(candidate, Interval)
        else Interval(*candidate)
        for candidate in candidates
    ]


def _is_interval_pair(candidates: list[object]) -> bool:
    return len(candidates) == 2 and all(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        for value in candidates
    )


def _minimize_intervals(candidates: list[Interval]) -> tuple[Interval, ...]:
    unique = set(candidates)
    return tuple(
        sorted(
            interval
            for interval in unique
            if not any(
                other != interval
                and other.lower <= interval.lower
                and other.upper <= interval.upper
                for other in unique
            )
        )
    )


class IntervalSet:
    """A minimized set of cost intervals."""

    __slots__ = ("_intervals",)

    def __init__(
        self,
        intervals: Iterable[Interval | Sequence[float]] | Interval = (),
    ):
        candidates = _normalize_candidates(intervals)
        self._intervals = _minimize_intervals(candidates)

    @classmethod
    def zero(cls) -> "IntervalSet":
        return cls()

    @classmethod
    def one(cls) -> "IntervalSet":
        return cls((Interval(0, 0),))

    @classmethod
    def singleton(cls, interval: Interval | Sequence[float]) -> "IntervalSet":
        return cls((interval,))

    @property
    def intervals(self) -> tuple[Interval, ...]:
        return self._intervals

    def minimize(self) -> "IntervalSet":
        return self

    def alternative(self, other: "IntervalSet") -> "IntervalSet":
        _require_interval_set(other)
        return IntervalSet((*self._intervals, *other._intervals))

    def combine(self, other: "IntervalSet") -> "IntervalSet":
        _require_interval_set(other)
        sums = (
            left + right
            for left in self._intervals
            for right in other._intervals
        )
        return IntervalSet(sums)

    def scalar_multiply(self, weight: float) -> "IntervalSet":
        _validate_weight(weight)
        scaled = (
            Interval(interval.lower * weight, interval.upper * weight)
            for interval in self._intervals
        )
        return IntervalSet(scaled)

    def __iter__(self) -> Iterator[Interval]:
        return iter(self._intervals)

    def __len__(self) -> int:
        return len(self._intervals)

    def __bool__(self) -> bool:
        return bool(self._intervals)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, IntervalSet) and self._intervals == other._intervals

    def __repr__(self) -> str:
        return f"IntervalSet({self._intervals!r})"


def _require_interval_set(other: IntervalSet) -> None:
    if not isinstance(other, IntervalSet):
        raise TypeError("Interval-set operations require another IntervalSet.")


def _validate_weight(weight: float) -> None:
    if (
        not isinstance(weight, (int, float))
        or isinstance(weight, bool)
        or not isfinite(weight)
        or weight <= 0
    ):
        raise ValueError("The interval-set weight must be finite and positive.")


def _format_bound(value: float) -> str:
    return "∞" if value == float("inf") else f"{value:g}"


def format_interval_set(intervals: IntervalSet) -> str:
    """Format intervals consistently for the command-line report."""
    if not intervals:
        return "∅"
    values = (
        f"[{_format_bound(interval.lower)}, {_format_bound(interval.upper)}]"
        for interval in intervals
    )
    return "{" + ", ".join(values) + "}"
