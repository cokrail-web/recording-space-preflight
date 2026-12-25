"""Command-line entry point for a local, read-only recording preflight."""
from argparse import ArgumentParser, ArgumentTypeError
from dataclasses import asdict
import json
from pathlib import Path
import shutil
import stat
import sys
from typing import Optional, Sequence

from . import __version__
from .core import (
    DEFAULT_MARGIN_PERCENT,
    DEFAULT_RESERVE_MIB,
    MIB,
    Estimate,
    estimate,
)


MESSAGES = {
    "en": {
        "heading": "Recording space preflight",
        "output": "Estimated output",
        "margin": "Extra margin",
        "reserve": "Free-space reserve",
        "required": "Estimated free space needed",
        "available": "Free space available",
        "spare": "Spare after estimate",
        "shortfall": "Estimated shortfall",
        "fit": "Enough space for this estimate, including the reserve.",
        "no_fit": "Not enough space for this estimate, including the reserve.",
        "manual": "Free space is a manually supplied value.",
        "measured": "Free space was measured at the destination directory.",
        "warning": "Estimate only: settings, content, other disk use and limits may differ.",
        "bytes": "bytes",
        "sample_error": "Cannot obtain the size of a non-empty regular sample file.",
        "dest_error": "Cannot obtain free space for the destination directory.",
    },
    "tr": {
        "heading": "Ekran kaydı alan ön kontrolü",
        "output": "Tahmini çıktı",
        "margin": "Ek güvenlik payı",
        "reserve": "Boş alan rezervi",
        "required": "Tahmini gerekli boş alan",
        "available": "Mevcut boş alan",
        "spare": "Tahmin sonrası kalan pay",
        "shortfall": "Tahmini alan açığı",
        "fit": "Bu tahmin için rezerv dahil yeterli alan var.",
        "no_fit": "Bu tahmin için rezerv dahil yeterli alan yok.",
        "manual": "Boş alan değeri elle girildi.",
        "measured": "Boş alan hedef dizinde ölçüldü.",
        "warning": "Yalnızca tahmindir: ayarlar, içerik, diğer disk kullanımı ve sınırlar değişebilir.",
        "bytes": "bayt",
        "sample_error": "Boş olmayan normal bir örnek dosyasının boyutu alınamadı.",
        "dest_error": "Hedef dizinin boş alanı alınamadı.",
    },
}


def nonnegative(value: str) -> int:
    """Read a decimal integer (no fractions, units or separators)."""
    # Cap the length to avoid enormous allocations or huge malformed input.
    if not value.isascii() or not value.isdecimal() or len(value) > 19:
        raise ArgumentTypeError("expected a nonnegative decimal integer (up to 19 digits)")
    return int(value)


def positive(value: str) -> int:
    number = nonnegative(value)
    if number == 0:
        raise ArgumentTypeError("expected a positive integer")
    return number


def parser() -> ArgumentParser:
    p = ArgumentParser(
        prog="recording-space-preflight",
        description="Estimate recording storage from a representative sample. Read-only.",
        epilog="Exit: 0 = fits estimate, 1 = shortfall, 2 = invalid input or unreadable path.",
    )
    sample = p.add_mutually_exclusive_group(required=True)
    sample.add_argument("--sample-file", type=Path, help="read only this file's size")
    sample.add_argument("--sample-bytes", type=positive, help="sample size in exact bytes")
    p.add_argument("--sample-seconds", required=True, type=positive, help="sample duration in whole seconds")

    duration = p.add_mutually_exclusive_group(required=True)
    duration.add_argument("--target-seconds", type=positive, help="planned recording duration in seconds")
    duration.add_argument("--minutes", type=positive, help="planned recording duration in whole minutes")

    destination = p.add_mutually_exclusive_group(required=True)
    destination.add_argument("--dest", type=Path, help="existing folder where the recording will be saved")
    destination.add_argument("--free-bytes", type=nonnegative, help="manual free-space value, in bytes")

    p.add_argument("--margin-percent", type=nonnegative, default=DEFAULT_MARGIN_PERCENT,
                   help=f"extra space as a percent of the estimated output (default {DEFAULT_MARGIN_PERCENT})")
    p.add_argument("--reserve-mib", type=nonnegative, default=DEFAULT_RESERVE_MIB,
                   help=f"additional free-space reserve in MiB (default {DEFAULT_RESERVE_MIB})")
    p.add_argument("--lang", choices=("en", "tr"), default="en", help="language for the result")
    p.add_argument("--json", action="store_true", help="machine-readable report without paths or filenames")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def file_size(path: Path) -> int:
    # Only read metadata; never open or decode the sample.
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size <= 0:
        raise ValueError("not a non-empty regular file")
    return info.st_size


def free_space(path: Path) -> int:
    if not stat.S_ISDIR(path.stat().st_mode):
        raise ValueError("destination is not an existing directory")
    return shutil.disk_usage(path).free


def human_size(value: int, byte_label: str) -> str:
    # Integer rounding to two display decimals; byte count remains exact.
    hundredths = (value * 100 + MIB // 2) // MIB
    return f"{hundredths // 100}.{hundredths % 100:02d} MiB ({value} {byte_label})"


def render_text(result: Estimate, language: str, source: str) -> str:
    msg = MESSAGES[language]
    rows = [
        ("output", result.estimated_output_bytes),
        ("margin", result.margin_bytes),
        ("reserve", result.reserve_bytes),
        ("required", result.required_free_bytes),
        ("available", result.available_free_bytes),
        ("spare" if result.fits_estimate else "shortfall",
         result.spare_after_requirement_bytes if result.fits_estimate else result.shortfall_bytes),
    ]
    return "\n".join(
        [msg["heading"], "-" * len(msg["heading"])]
        + [f"{msg[label]}: {human_size(value, msg['bytes'])}" for label, value in rows]
        + ["", msg["fit" if result.fits_estimate else "no_fit"], msg[source], msg["warning"]]
    )


def render_json(result: Estimate, source: str) -> str:
    """Build a path-free report. Numeric data may still be personal."""
    return json.dumps(
        {
            "schema_version": 1,
            **asdict(result),
            "fits_estimate": result.fits_estimate,
            "spare_after_requirement_bytes": result.spare_after_requirement_bytes,
            "free_space_source": source,
            "estimate_only": True,
        },
        indent=2,
        sort_keys=True,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parser().parse_args(argv)
    messages = MESSAGES[args.lang]
    if args.sample_file is not None:
        try:
            sample_bytes = file_size(args.sample_file)
        except (OSError, ValueError):
            print(messages["sample_error"], file=sys.stderr)
            return 2
    else:
        sample_bytes = args.sample_bytes
    if args.dest is not None:
        try:
            free_bytes = free_space(args.dest)
        except (OSError, ValueError):
            print(messages["dest_error"], file=sys.stderr)
            return 2
        source = "measured"
    else:
        free_bytes = args.free_bytes
        source = "manual"
    target_seconds = args.target_seconds if args.target_seconds is not None else 60 * args.minutes
    result = estimate(
        sample_bytes=sample_bytes,
        sample_seconds=args.sample_seconds,
        target_seconds=target_seconds,
        margin_percent=args.margin_percent,
        reserve_bytes=args.reserve_mib * MIB,
        free_bytes=free_bytes,
    )
    print(render_json(result, source) if args.json else render_text(result, args.lang, source))
    return 0 if result.fits_estimate else 1
