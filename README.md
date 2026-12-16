# Time for mind

A minimal meditation timer that lives in the Linux system tray.

[![release](https://img.shields.io/github/v/release/leodesio/timeformind?color=7fb8a4)](https://github.com/leodesio/timeformind/releases)
![license](https://img.shields.io/badge/license-MIT-blue)
![platform](https://img.shields.io/badge/platform-Linux-lightgrey)

Pick a duration, close your eyes, and let background music play while the
timer runs. The music fades out gently as the session comes to an end.

> **Status:** early development (0.x). Settings and behaviour may change
> between minor versions until 1.0.0.

## Features

- Preset durations of **5, 10 and 15 minutes**, plus a **custom** duration.
- Remembers the **last selected duration**.
- **Tray icon** with a progress ring and the minutes left (seconds in the last minute).
- Optional **floating countdown**: a tiny always-on-top window you can drag
  anywhere; it remembers its position.
- **Background music** with a 5-second fade-in and a configurable **fade-out**
  at the end of the session (60 seconds by default, at most half the session).
- **Start on login** toggle (XDG autostart, works with XFCE "Session and Startup").
- Single instance: launching it again opens the existing control panel.

Tested on Debian 12 with XFCE. It should work on any desktop with a
StatusNotifier/XEmbed system tray and PulseAudio or PipeWire.

## Requirements

```bash
sudo apt install python3-pyqt5 python3-numpy ffmpeg pulseaudio-utils
```

`pacat` (from `pulseaudio-utils`) works with both PulseAudio and PipeWire.

## Installation

```bash
git clone https://github.com/leodesio/timeformind.git time-for-mind
cd time-for-mind
./install.sh
```

This links `~/.local/bin/time-for-mind` and adds an entry to your
applications menu. To remove it, run `./uninstall.sh`.

## Background music

Time for mind **does not ship any music**. Put an audio file named `music.*`
(`.opus`, `.ogg`, `.mp3`, `.m4a`, `.flac`, `.wav`, …) in:

```
~/.local/share/time-for-mind/
```

or point `audio_path` in the configuration to any audio file you own.

For convenience, `scripts/fetch_audio.sh <URL>` downloads the audio track of a
URL with [yt-dlp](https://github.com/yt-dlp/yt-dlp) into that folder. See the
disclaimer below before using it.

## Usage

| Action | Result |
|---|---|
| Right click on the tray icon | Quick menu: start 5/10/15/custom, pause, stop, open panel, options |
| Middle click on the tray icon | Pause / resume |
| Click on the floating countdown | Open or close the control panel (drag to move it) |

Command line:

```
time-for-mind [--show] [--version]
```

## Configuration

Settings are stored in `~/.config/time-for-mind/config.json` and can be edited
from the control panel.

| Key | Default | Description |
|---|---|---|
| `last_choice` | `"10"` | `"5"`, `"10"`, `"15"` or `"custom"` |
| `custom_minutes` | `20` | Custom duration in minutes |
| `fade_seconds` | `60` | Length of the final fade-out |
| `fade_in_seconds` | `5` | Length of the initial fade-in |
| `volume` | `80` | 0–100 |
| `show_floating` | `true` | Show the floating countdown |
| `audio_path` | `""` | Audio file to play (empty = `music.*` in the data folder) |

## Project layout

```
bin/time-for-mind          launcher (uses /usr/bin/python3)
time_for_mind/app.py       tray, timer logic, single instance
time_for_mind/widgets.py   control panel, floating countdown, dynamic tray icon
time_for_mind/audio.py     ffmpeg → numpy gain → pacat (smooth fades)
time_for_mind/config.py    persistent settings
time_for_mind/autostart.py XDG autostart entry
scripts/fetch_audio.sh     optional audio download helper
```

## Versioning

This project follows [Semantic Versioning](https://semver.org/). See
[CHANGELOG.md](CHANGELOG.md) for release notes.

## Bug reports, contributions and forks

- **Bug reports are welcome.** If something doesn't work, please open an issue.
  The maintainer will review it and fix it when possible.
- **Code contributions are not accepted at this time.** Pull requests will be
  closed without review. Feel free to describe the change you'd like in an issue
  instead.
- **Forks are welcome.** You are free to fork the project and build your own
  version under the terms of the [MIT license](LICENSE).

See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

## Disclaimer

Time for mind is a timer. It does not host, distribute, link to or endorse any
audio or other third-party content.

The optional `scripts/fetch_audio.sh` helper is provided for convenience only.
**You are solely responsible** for making sure you have the right to download
and use any content you fetch with it, and that doing so complies with the
terms of service of the source platform and with the copyright laws of your
jurisdiction. The authors and contributors of this project accept no liability
for any misuse.

This software is provided "as is", without warranty of any kind. See
[LICENSE](LICENSE).

## License

[MIT](LICENSE)
