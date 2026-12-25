# Contributing

Thanks for helping improve the utility. Small, reproducible reports and
fixes are welcome.

1. Open an issue describing the problem or proposed behavior. Please share
   synthetic inputs or a redacted numeric report, not recordings or personal
   paths.
2. Keep the estimate independent of the filesystem. Avoid runtime dependencies
   unless a substantial user benefit is documented.
3. Add or update unit and CLI tests and document changes in both READMEs.
4. Run `python -m unittest discover -s tests -v` before submitting a pull request.

The first release is intentionally small: no recording controls, automatic
cleanup, upload, content decoding, repair or diagnostics claims. Features
should have a clearly described user need and verifiable behavior.

Use respectful, constructive communication. Contributions will be reviewed;
please do not manipulate stars, reviews, downloads or activity metrics.
