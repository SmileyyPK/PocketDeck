# PocketDeck 2.0 development guide

## Connect a computer

The desktop editor runs on a separate loopback port. By default the phone server binds one private IPv4 address on port 8791. Set a stable address with a DHCP reservation or a local DNS name. Each computer needs its own certificate and settings directory.

In **Settings → HTTPS settings → Set up HTTPS automatically**, PocketDeck creates a local certificate authority and a server certificate for the selected LAN IP. This replaces the saved HTTPS configuration. The QR code serves only the public CA certificate over HTTP for five minutes. Use trusted Wi-Fi. Compare the entire SHA-256 fingerprint on the phone with the desktop before trusting it. If you cannot verify it, stop. A trusted CA can certify other websites too. Keep the private files in `~/.pocketdeck/auto-tls` on this computer and remove the CA from the phone when no longer needed.

Install the profile and enable full certificate trust on iOS, or install a CA certificate in Android security settings. Quit and reopen PocketDeck, then scan the separate pairing code. Repeat setup for another phone or an expired QR code. On startup the app renews the 90-day server certificate when fewer than 21 days remain or the IP changes. The CA stays the same. Explicit command-line HTTPS options take precedence.

For manual setup, supply a certificate chain valid for that IP or DNS name and trusted by the phone, plus its matching private key. Use the existing trust setup on your devices. Never send the private key to the phone. For example, with a local DNS name that resolves to the Mac, run

```sh
python -m pocketdeck --ip 192.168.1.23 --hostname studio.local --cert /path/to/chain.pem --key /path/to/private.pem
```

Use **Settings → HTTPS settings → Advanced settings** on the computer to enter absolute paths and an optional DNS name, then restart. Only paths and the name are stored in transport.json. Command line paths take priority. The packaged application also detects `~/.pocketdeck/cert.pem` and `~/.pocketdeck/key.pem`. A missing half of the pair or an invalid certificate disables the phone server until corrected in the local editor. Without either file the basic controls still use HTTP. Do not use HTTP on shared networks. Never forward the port to the internet.

Scan the QR code, compare both codes and choose a role. View only displays the current layout. Control can change panels and use configured controls. Edit also changes shared layouts. Only the local editor defines macros. Any controlling device can run actions placed on the deck. Review layouts and actions before sharing. A permission to edit also permits placing existing macros on tiles.

Up to 16 browsers can pair. Use **Add device** for each new request. **Disconnect** revokes one device. On HTTPS, **Remember** stores a browser credential in local storage and its digest on the computer. Treat browser storage as private. Restarting clears temporary devices, timers and touchpad grants. Reopen the same HTTPS origin to reconnect. Each computer pairs independently. Save other HTTPS origins under **Computers** on the phone for quick switching. Opening another computer requires prior approval on that origin or a fresh QR code.

Install the panel from the browser's home screen menu where supported. The service worker requires a live connection. Some browsers isolate home screen storage. Screen wake lock, vibration, full screen and device motion depend on browser support.

## Layouts

**Layout** sets portrait and landscape grids separately. The row count sizes the cells. Content beyond that height scrolls. A theme changes the background and tile accent. Select a tile to customize its width, label, emoji, PNG or SVG icon and gradient. The browser rasterizes icons to 64 × 64 PNG. Drag to reorder or use the move buttons. **Open panel** links to another profile. Swipe sideways on the phone to switch panels.

**Templates** creates an independent presentation, media, monitoring or study panel. **Follow active app** matches comma-separated process names in Layout, for example `Keynote, POWERPNT` or `Music, Spotify`. On Windows omit the .exe suffix. **Pin profile** suspends automatic switching. The app starts pinned.

**Import JSON** replaces profiles after confirmation. Export a backup first. Profile files contain language and appearance plus references to desktop actions. Keep files below 2 MB. To share layouts across computers, point `--sync-folder` or `POCKETDECK_SYNC_FOLDER` at a trusted, already synchronized directory. The first computer seeds PocketDeck.layouts.json. An existing shared file takes precedence. Selection, language, macros and device approvals stay local. Stale writes are rejected when a change is visible. Avoid simultaneous editing on disconnected computers. The sync provider handles offline conflicts.

## Actions and remote input

Use **Desktop actions → New macro**. Add steps, reorder with the arrow, then save. Assign the name to a Macro tile. Tap runs the main steps. An optional second sequence alternates with the first. Holding for 550 ms selects the hold sequence. Stop interrupts waits and prevents further steps. It cannot undo completed changes. Lock and sleep request confirmation. Macro execution requires HTTPS. The local actions.json stores values in plain text. Do not use it for secrets.

Use a full path for a file or folder. Apps use a Mac application name or a Windows path. Keyboard shortcuts use key names joined by +. Paste replaces the clipboard. The Mac microphone toggle restores input at 50%. Brightness uses the main display on macOS and supported Windows displays. The private macOS DisplayServices interface may be unavailable on some OS versions or external displays. System permissions and foreground focus matter. Pomodoro starts a 25-minute interval. Break starts a separate five-minute interval. Reset clears the stopwatch and countdown.

Under an approved device, grant **Touchpad & keyboard** only to a trusted controller on HTTPS. It can click and enter text into the active window. Open the same tool on the phone. Drag to move, use two fingers to scroll, or enable motion tracking. Disable it on the computer to withdraw access.

## Extensions and integrations

Copy a reviewed JSON file such as [actions.json](../examples/actions.json) to `~/.pocketdeck/extensions/` and restart. Version 1 extensions are declarative sequences of supported desktop steps. Each unique alphanumeric ID maps to a name and three lists named tap, off and hold. Each step is a pair of strings. Invalid packs or conflicting IDs prevent loading. Reuse IDs across computers to share compatible tiles. Keep credentials outside JSON.

| Integration | Desktop setup |
| --- | --- |
| SmileyyHub | Enter an installed module ID such as fastqr. PocketDeck opens the entry recorded by the local Hub manifest. |
| OBS Studio | Local WebSocket server on 4455 and POCKETDECK_OBS_PASSWORD. Enter a scene, microphone input, or Scene name followed by a vertical bar and source name. Recording is a toggle. |
| Home Assistant | POCKETDECK_HA_HOST is a trusted HTTPS hostname with optional port. Set POCKETDECK_HA_TOKEN in the desktop environment. Enter a light, switch, fan or scene entity ID. |
| Hue | Use the Home Assistant Hue integration and a light entity ID. |
| Spotify | In Settings → Spotify, enter your Spotify app Client ID and approve access in the browser. Register the exact redirect http://127.0.0.1:8792/callback in your Spotify app. PKCE authorization uses the system keychain and automatically refreshes access. Disconnect removes the saved grant locally. Spotify requires an active player and a suitable account. A legacy POCKETDECK_SPOTIFY_TOKEN is optional and cannot renew itself. Without authorization, playlist links open in the registered handler. |
| Discord | Mute and deafen send standard shortcuts to the foreground application. |
| Obsidian | Create or open a named note via the registered URI scheme. |

No integration requires a PocketDeck account. Services may require accounts, permissions, subscriptions or a running desktop app. Environment variables must reach the launched process. Login launch reuses the current command-line options except the settings flag. Use absolute paths. The audio and hardware widgets show a dash when a sensor is unavailable.

## Smileyy controls

Use Desktop actions to add a step, save the macro and assign it to a Macro tile. The computer must run the corresponding utility with its default shortcuts for FastQR (clipboard to QR), TranslateIT (translate selection), UsefulBar (launcher) and Clipzy (history). Pinned text uses a one-based position among pinned text clips ordered by most recent use. Contents are pasted locally and never included in the layout. SweepIT runs a dry run through the Hub installation. An empty path uses Downloads. The Top CPU app tile shares the busiest visible process name and CPU percentage with authorized viewers. Add it only if appropriate.

**Optional companion builds** are required for Downloadly and SeeTheMusic. Run the corresponding companion application before using its controls. The Downloadly widget shows progress and the pause or resume macro steps control a download at the next progress callback. Conversion cannot be paused. SeeTheMusic accepts next, auto, neon, papier or noc. Both use a local mailbox in ~/.pocketdeck/bridge and ignore stale commands.

For development, run `python companions/prepare.py Downloadly` or `python companions/prepare.py SeeTheMusic` with a fresh output directory. Each command creates a detached copy under build/companions. Install that copy's requirements and PyInstaller in a separate environment and run `python packaging/build.py` from the copy. For Apple Silicon builds with missing NEON detection on Qt 6.8.3, use PySide6-Essentials 6.11.3 in the SeeTheMusic environment. These companion changes do not modify the public application repositories.

## Gamepad preview

Available from RC2. Use HTTPS and pair a phone with **Control** or **Edit layout** permission. On the laptop, choose **Gamepad** next to the device. Select a layout and output, then **Enable for this phone**. On the phone tap **Gamepad** in the header. Landscape works best for simultaneous stick and button input. Triggers send full press or release.

| Output | How to use it |
| --- | --- |
| Windows virtual controller | Requires the separately installed [ViGEmBus driver](https://github.com/nefarius/ViGEmBus/releases). This retired driver is optional. [vgamepad](https://github.com/yannbouteiller/vgamepad) creates an Xbox 360 or DualShock 4 controller according to the layout. Start the game after enabling the controller. |
| macOS generic HID | Experimental. Both layouts request the same generic gamepad through IOKit. A build authorized for virtual HID may be required. The preview has no Apple-issued virtual HID entitlement. It cannot promise Xbox or PlayStation device identity. |
| Emulator · DSU | Add a [DSU](https://v1993.github.io/cemuhook-protocol/) input source at `127.0.0.1:26760` in an emulator that reads button and stick data. Some clients only read motion, which this mode does not provide. This works locally without a virtual device driver. |
| Keyboard | Sends key presses to the foreground window. On macOS, check Accessibility permissions. Map WASD and arrows in the game. A/B/X/Y or ×/○/□/△ send Space/K/J/I. Bumpers send Q/E, triggers Z/X, stick clicks Shift/F and menu buttons Tab/Enter. |

Only one phone can control the gamepad. Switching devices or outputs replaces the current controller. Closing the phone panel releases held input. The host also resets input on WebSocket disconnection or after about half a second without reports. Choose **Disable gamepad** on the laptop to remove the controller. The grant is cleared when PocketDeck exits, including for remembered phones.
