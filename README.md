<div align="center">
<img src="assets/icon.svg" width="96" alt="">
<h1>📱 PocketDeck</h1>
<b>Turn your phone into a live control panel for your Mac or Windows PC.</b><br>
Arrange controls in your desktop browser, scan the QR code and approve your devices on your trusted Wi-Fi.

[![Tests](https://github.com/SmileyyPK/PocketDeck/actions/workflows/tests.yml/badge.svg)](https://github.com/SmileyyPK/PocketDeck/actions/workflows/tests.yml)
![Windows and macOS](https://img.shields.io/badge/macOS-Windows-ff2a3d)
![Python](https://img.shields.io/badge/Python-3.9+-ff2a3d)
![Languages](https://img.shields.io/badge/EN-PL-ff2a3d)
![License](https://img.shields.io/badge/license-MIT-ff2a3d)

[Smileyy apps](https://smileyypk.github.io/) · [Releases](https://github.com/SmileyyPK/PocketDeck/releases)
</div>

## At a glance

| Task | Action |
| --- | --- |
| Connect | Scan, compare the six digits on both devices, approve on the computer |
| Edit | Click or drag a control into the grid, click its tile to change its appearance |
| Switch | Select a profile on either device |
| Stop | Settings → Stop PocketDeck. Closing the tab alone leaves the service running |

[Features](#-features) · [Downloads](#downloads) · [First run](#first-run) · [Privacy](#privacy) · [Development](#development) · [License](#license)

## ✨ Features

| | Feature | Behavior |
| --- | --- | --- |
| 🎤 | Presentation | Previous/next for a foreground Keynote show on macOS or PowerPoint desktop show on Windows |
| ⏱ | Stopwatch | Start, pause and confirm reset. Computer time remains authoritative across phone sleep |
| 🎧 | Media | System volume steps, Apple Music play/pause on macOS, system media key on Windows |
| 🎛 | Studio | Responsive grids, custom icons, colors, labels and widths, rearrange, duplicate, rename and undo |
| 📡 | Local sync | Multiple approved devices, WebSocket notifications and polling fallback. No account or internet required |
| 🧩 | Automation | Desktop action builder, hold actions, toggles, cancellation and extension packs |
| 📊 | Widgets | CPU, RAM, network rates, battery, timers and optional Spotify metadata |
| 🎮 | [Gamepad preview](docs/studio.md#gamepad-preview) | Xbox and PlayStation layouts, two sticks, multi-touch and four output options across Windows and macOS. Available from RC2. |
| 🖱 | Remote | Individually approved touchpad, motion and keyboard controls over HTTPS |

**Public 2.0 release candidate 3.** Use Settings → HTTPS settings → **Set up HTTPS automatically** Downloadly and SeeTheMusic controls use the optional companion builds on the same release page. See the [studio guide](docs/studio.md) for HTTPS, remembered devices, desktop actions, integrations and multi-computer sync.

## Downloads

[Download RC3](https://github.com/SmileyyPK/PocketDeck/releases/tag/v2.0.0-rc.3) · [Instrukcja po polsku](docs/Start-PL.md)

| Target | File |
| --- | --- |
| Mac with Apple silicon | [PocketDeck-macOS-AppleSilicon.zip](https://github.com/SmileyyPK/PocketDeck/releases/latest/download/PocketDeck-macOS-AppleSilicon.zip) |
| Intel Mac | [PocketDeck-macOS-Intel.zip](https://github.com/SmileyyPK/PocketDeck/releases/latest/download/PocketDeck-macOS-Intel.zip) |
| Windows x64 | [PocketDeck-Windows.exe](https://github.com/SmileyyPK/PocketDeck/releases/latest/download/PocketDeck-Windows.exe) |

Extract the Mac ZIP before opening the app. For the Windows source ZIP, extract the entire folder and run PocketDeck.cmd with Python 3.12 installed. Build-Windows.cmd creates a private virtual environment and builds a single executable with internet access for build dependencies.

## First run

1. Put both devices on a trusted private network. Open PocketDeck. Your default browser hosts the editor.
2. Scan the rotating QR code within two minutes. Compare the digits and approve the matching request. Reject unfamiliar requests.
3. Start the slideshow in the foreground or choose Media. Use the phone controls. Allow required local network and automation permissions only for the app you trust.
4. Edit tiles on the computer. Changes propagate to the phone. Duplicate a profile before experimenting. Undo history is in memory.
5. Disconnect to revoke the phone. Stop the service from the settings menu before closing the computer tab.

### Settings

Settings changes the UI language. SmileyyHub can pass `--language en`, `--language pl` and `--settings`. Profiles and language persist in `~/.pocketdeck/profiles.json`. To preview the editor without running the service open `pocketdeck/web/index.html`. Preview changes are temporary.

## Privacy

**HTTP is unencrypted when no certificate is configured.** Use only an isolated trusted private network. Configure [HTTPS](docs/studio.md) for remembered devices, remote input and macros. Pairing alone does not encrypt traffic. Keep the port private. The desktop editor is bound to loopback. Optional service integrations connect to their providers.

## Troubleshooting

- Missing QR or unreachable computer: check your private Wi-Fi and local firewall permissions. Guest Wi-Fi may isolate peers. On a multihomed computer run `python -m pocketdeck --ip 192.168.1.23` with the computer's actual private IPv4 address.
- Wrong or expired code: reject and scan a fresh invitation. A new browser tab may need new pairing.
- No slide movement: bring a running supported show to the foreground. Protected audio outputs may reject volume changes. Windows controls use Windows PowerShell.
- Lost desktop tab: open Editor from the tray icon.

## Development

Use Python 3.12 in a virtual environment. On Windows, set `$env:VGAMEPAD_SKIP_VIGEMBUS_INSTALL = "true"` in PowerShell before installing dependencies to skip the driver's installer. The packaged app never installs drivers.

```sh
python -m pip install -r requirements.txt
python -m pocketdeck
python -m unittest -v
python -m pocketdeck --self-test
python -m pip install pyinstaller pillow
python packaging/build.py
```

Optional browser integration test and real screenshots: install Playwright, run `python -m playwright install chromium`, then `python -m tests.browser`. The test uses two loopback origins with OS commands stubbed. Verify real device pairing, app focus, sleep recovery, volume and presentation actions on both platforms before release.

### Architecture

`core.py` manages approval, revisions, sequence numbers and profiles. `__main__.py` serves the editor and phone on separate addresses. `actions.py` contains OS adapters. `web/` contains the offline bilingual UI and bundled QR renderer.

### Releases and removal

Build on each target architecture. The build script checks the packaged entry point and assets. The release workflow handles version tags and manual test builds. Verify artifacts before publishing. To uninstall, stop the app, remove the executable or app bundle, and optionally remove your profile folder.

## License

[MIT](LICENSE) © 2026 Smileyy. Bundled fonts include their OFL notices. QRCode by Kazuhiko Arase and the qrcode-terminal adaptation are credited in [qr-license.txt](pocketdeck/web/qr-license.txt).

Made by Smileyy · [More apps](https://smileyypk.github.io/)
