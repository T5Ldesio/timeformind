# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
While the version is below 1.0.0, minor releases may include breaking changes.

## [Unreleased]

## [0.2.0] - 2026-12-16

### Changed

- Left-clicking the tray icon no longer opens the control panel. Open it from the
  tray menu ("Open panel…") or by clicking the floating countdown.

## [0.1.0] - 2026-12-16

### Added

- System tray icon with a progress ring and the time left.
- Preset durations of 5, 10 and 15 minutes, plus a custom duration.
- The last selected duration is remembered between runs.
- Pause, resume and stop from the tray menu, the control panel or the floating countdown.
- Small frameless, always-on-top floating countdown, visible on every workspace and independent of the control panel; it can be dragged and remembers its position.
- Background music during a session with a 5-second fade-in and a configurable fade-out at the end.
- "Start on login" toggle using an XDG autostart entry.
- Single-instance behaviour: launching the app again opens the existing panel.
- Minimizing the control panel hides it to the tray; clicking the tray icon or the floating countdown opens it again.
- Brain-and-hourglass application icon (SVG) for the applications menu, the dock and the taskbar, plus a simplified version for the tray.
- `install.sh`, `uninstall.sh` and `scripts/fetch_audio.sh` helper scripts.
