# Contributing

Thanks for your interest in Time for mind!

## Reporting bugs

Bug reports are welcome. Please open an issue and include:

- what you expected to happen and what happened instead;
- steps to reproduce it;
- your distribution and desktop environment (e.g. Debian 12, XFCE);
- the output of `time-for-mind --version`;
- any error output, if you ran it from a terminal.

The maintainer will review each report and fix confirmed bugs when possible.
Feature ideas can also be shared as issues, but there is no commitment to
implement them.

## Pull requests

This project is **not accepting code contributions** at this time. Pull
requests will be closed without review. This is not a judgement of your work;
it simply keeps the project small and easy to maintain.

## Forks

Forks are welcome. The project is released under the [MIT license](LICENSE),
so you are free to fork it, change it and publish your own version, as long as
you keep the copyright and license notice.

## Maintainer notes

### Development

```bash
sudo apt install python3-pyqt5 python3-numpy ffmpeg pulseaudio-utils
./bin/time-for-mind --show
```

Code style: PEP 8, type hints, and English for code, comments and UI texts.
Do not commit audio or other third-party content to the repository.

### Releasing

Versions follow [Semantic Versioning](https://semver.org/). To release:

1. Bump `__version__` in `time_for_mind/__init__.py`.
2. Move the `[Unreleased]` entries in `CHANGELOG.md` to a new version section.
3. Commit, then tag: `git tag -a vX.Y.Z -m "vX.Y.Z"`.
