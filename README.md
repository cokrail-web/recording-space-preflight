# Recording Space Preflight

[Türkçe](README.tr.md) · Version 0.1.0 (alpha)

A small, dependency-free Python utility that estimates **how much free disk
space you should have before a long recording**. The problem: a recorder may
stop or struggle when storage runs low; the destination may even be a drive
other than the system drive. A short representative sample gives a rough
planning estimate without opening or uploading the recording.

The tool is **read-only**. It checks the sample's file size and, if requested,
free space on an existing destination folder. It does not record, decode,
repair, delete, or move anything.

## Quick start

Install Python 3.9 or later. From the extracted project directory run
`python -m recording_space_preflight --help`. On Windows, `py -3` may be
available instead of `python`; on macOS/Linux, `python3` may be needed.

1. Make and save a representative test recording on the intended device with
   the same encoder, resolution, frame rate, audio settings and content
   activity as the planned recording.
2. Get its actual duration in whole seconds from your media player or file
   properties. Use a sufficiently long sample, e.g. 60–120 seconds.
3. Inspect the intended destination folder (not necessarily C:) or enter its
   available free bytes manually.

**Real destination example (Windows PowerShell):**

```powershell
py -3 -m recording_space_preflight --sample-file "C:\Users\Example\Videos\sample.mp4" --sample-seconds 60 --minutes 45 --dest "D:\Recordings" --lang en
```

The sample path and destination are examples. Substitute a real, existing
sample file and directory. Quotes are important for paths containing spaces.
For macOS/Linux, use the same options with paths appropriate to your machine.

**Repeatable manual example (any OS):**

```sh
python -m recording_space_preflight --sample-bytes 8388608 --sample-seconds 60 --minutes 45 --free-bytes 2147483648 --reserve-mib 0 --json
```

For this synthetic 8 MiB/60-second sample and a 45-minute target, the expected
output is 360 MiB, the default 25% extra margin is 90 MiB, and required free
space is 450 MiB when the reserve is explicitly set to zero. Normal runs also
leave a **default 1024 MiB reserve**, adjustable with `--reserve-mib`. It is a
planning choice, not a recommended minimum for every device and not a
guarantee of adequate temporary space.

### Optional local install

The source-directory command above needs only Python. To install a command
entry point in an environment with a suitable build backend, run
`python -m pip install --no-build-isolation .`. The build requires a local
setuptools >=77 and, on some versions, wheel. Use a virtual environment to
avoid changing your system Python. Then run `recording-space-preflight --help`.
There are no runtime Python dependencies. No registry package is promised.

## Options and output

| Input | Meaning |
| --- | --- |
| `--sample-file PATH` / `--sample-bytes N` | Existing sample's size, or actual size in bytes (choose one) |
| `--sample-seconds N` | Actual duration, whole seconds (positive integer) |
| `--target-seconds N` / `--minutes N` | Planned duration (choose one, positive integer) |
| `--dest DIR` / `--free-bytes N` | Existing save folder's measured free space, or manually entered bytes (choose one) |
| `--margin-percent N` | Nonnegative extra percent; default 25 |
| `--reserve-mib N` | Nonnegative additional reserve; default 1024 MiB |
| `--lang en\|tr` | Result language; default English. Command syntax and parser help are English. |
| `--json` | Numeric, path-free schema v1 report |

Use plain decimal integers, not commas or suffixes; a MiB is 1,048,576 bytes.
The CLI accepts up to 19 decimal digits in each numeric input.

All calculations use exact integers and round the output and percentage
overage **up** to whole bytes:

```text
estimated_output = ceil(sample_bytes × target_seconds / sample_seconds)
margin           = ceil(estimated_output × margin_percent / 100)
required_free    = estimated_output + margin + reserve_bytes
shortfall        = max(0, required_free - available_free)
```

Exit codes: **0** sufficient for the estimate (including the reserve);
**1** estimated shortage; **2** invalid input or unavailable path. JSON uses
schema version 1, byte/second fields, a Boolean `fits_estimate`, and
`free_space_source`, either `measured` or `manual`. A bad input prints an error
on stderr, not a successful report. Language does not change JSON keys.

The saved report contains no explicit file path, filename or computer
identifier. However, its numbers may still reveal personal details about a
recording or drive. Review it before sharing. The utility sends no network
requests or telemetry.

## What this cannot tell you

- This is a rough capacity estimate, not a recording-quality test or
  guarantee. A different scene, variable bitrate, encoder settings or another
  process can change actual space needs.
- It checks a single destination's current free space; recorders may write
  temporary files elsewhere. Filesystem file-size limits, per-user quotas,
  permissions, cloud sync, and recorder-imposed time limits are not checked.
- It does not inspect audio/video content, infer dropped frames or stuttering,
  validate that a capture is healthy, or determine why it ended early.
- A manually entered free-space value is trusted. The tool also cannot know
  whether a supplied target directory is really the recorder's destination.
- Keep original recordings and backups. If there is a shortage, review the
  destination and free space yourself; do not indiscriminately remove files.

## Testing and contributing

```sh
python -m unittest discover -s tests -v
```

The tests use synthetic numbers and temporary dummy files. A proposed GitHub
Actions matrix runs the same tests on Windows, Linux and macOS when enabled
on the published repository. No hosted test run is claimed by this source
bundle. See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md).

## License

MIT. See [LICENSE](LICENSE).
