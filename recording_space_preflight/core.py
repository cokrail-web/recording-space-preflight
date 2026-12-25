"""Pure, integer-only estimation math. Does not access the filesystem."""
from dataclasses import dataclass


MIB = 1024 * 1024
DEFAULT_MARGIN_PERCENT = 25
DEFAULT_RESERVE_MIB = 1024


def ceil_div(numerator: int, denominator: int) -> int:
    """Ceiling division for a nonnegative numerator and positive denominator."""
    return (numerator + denominator - 1) // denominator


def _validate_integer(name: str, value: int, minimum: int) -> None:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True)
class Estimate:
    """All sizes in bytes; durations in whole seconds."""
    sample_bytes: int
    sample_seconds: int
    target_seconds: int
    margin_percent: int
    reserve_bytes: int
    available_free_bytes: int
    estimated_output_bytes: int
    margin_bytes: int
    required_free_bytes: int
    shortfall_bytes: int

    @property
    def fits_estimate(self) -> bool:
        """True when free space is at least the estimated requirement."""
        return self.shortfall_bytes == 0

    @property
    def spare_after_requirement_bytes(self) -> int:
        return max(0, self.available_free_bytes - self.required_free_bytes)


def estimate(
    *,
    sample_bytes: int,
    sample_seconds: int,
    target_seconds: int,
    margin_percent: int,
    reserve_bytes: int,
    free_bytes: int,
) -> Estimate:
    """Scale a sample to a planned duration, round up, and include headroom.

    The estimate assumes a representative sample and comparable settings.
    Neither the calculated margin nor the reserve guarantees success.
    """
    for name, value, minimum in (
        ("sample_bytes", sample_bytes, 1),
        ("sample_seconds", sample_seconds, 1),
        ("target_seconds", target_seconds, 1),
        ("margin_percent", margin_percent, 0),
        ("reserve_bytes", reserve_bytes, 0),
        ("free_bytes", free_bytes, 0),
    ):
        _validate_integer(name, value, minimum)

    output = ceil_div(sample_bytes * target_seconds, sample_seconds)
    margin = ceil_div(output * margin_percent, 100)
    required = output + margin + reserve_bytes
    return Estimate(
        sample_bytes=sample_bytes,
        sample_seconds=sample_seconds,
        target_seconds=target_seconds,
        margin_percent=margin_percent,
        reserve_bytes=reserve_bytes,
        available_free_bytes=free_bytes,
        estimated_output_bytes=output,
        margin_bytes=margin,
        required_free_bytes=required,
        shortfall_bytes=max(0, required - free_bytes),
    )
