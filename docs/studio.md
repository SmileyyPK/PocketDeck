# PocketDeck 2.0 development guide

## Connect a computer

The desktop editor runs on a separate loopback port. By default the phone server binds one private IPv4 address on port 8791. Set a stable address with a DHCP reservation or a local DNS name. Each computer needs its own certificate and settings directory.

For HTTPS, supply a certificate chain valid for that IP or DNS name and trusted by the phone, plus its matching private key. Use the existing trust setup on your devices. Never send the private key to the phone. For example, with a local DNS name that resolves to the Mac, run

```sh
python -m pocketdeck --ip 192.168.1.23 --hostname studio.local --cert /path/to/chain.pem --key /path/to/private.pem
```

Use **Settings → HTTPS settings** on the computer to enter absolute paths and an optional DNS name, then restart. Only paths and the name are stored in transport.json. Command line paths take priority. The packaged application also detects `~/.pocketdeck/cert.pem` and `~/.pocketdeck/key.pem`. A missing half of the pair or an invalid certificate disables the phone server until corrected in the local editor. Without either file the basic controls still use HTTP. Do not use HTTP on shared networks. Never forward the port to the internet.

Scan the QR code, compare both codes and choose a role. View only displays the current layout. Control can change panels and use configured controls. Edit also changes shared layouts. Only the local editor defines macros. Any controlling device can run actions placed on the deck. Review layouts and actions before sharing. A permission to edit also permits placing existing macros on tiles.

Up to 16 browsers can pair. Use **Add device** for each new request. **Disconnect** revokes one device. On HTTPS, **Remember** stores a browser credential in local storage and its digest on the computer. Treat browser storage as private. Restarting clears temporary devices, timers and touchpad grants. Reopen the same HTTPS origin to reconnect. Each computer pairs independently. Save other HTTPS origins under **Computers** on the phone for quick switching. Opening another computer requires prior approval on that origin or a fresh QR code.

Install the panel from the browser's home screen menu where supported. The service worker requires a live connection. Some browsers isolate home screen storage. Screen wake lock, vibration, full screen and device motion depend on browser support.

## Layouts

**Layout** sets portrait and landscape grids separately. The row count sizes the cells. Content beyond that height scrolls. A theme changes the background and tile accent. Select a tile to customize its width, label, emoji, PNG or SVG icon and gradient. The browser rasterizes icons to 64 × 64 PNG. Drag to reorder or use the move buttons. **Open panel** links to another profile. Swipe sideways on the phone to switch panels.

**Templates** creates an independent presentation, media, monitoring or study panel. **Follow active app** matches comma-separated process names in Layout, for example `Keynote, POWERPNT` or `Music, Spotify`. On Windows omit the .exe suffix. **Pin profile** suspends automatic switching. The app starts pinned.

**Import JSON** replaces profiles after confirmation. Export a backup first. Profile files contain language and appearance plus references to desktop actions. Keep files below 2 MB. To share layouts across computers, point `--sync-folder` or `POCKETDECK_SYNC_FOLDER` at a trusted, already synchronized directory. The first computer seeds PocketDeck.layouts.json. An existing shared file takes precedence. Selection, language, macros and device approvals stay local. Stale writes are rejected when a change is visible. Avoid simultaneous editing on disconnected computers. The sync provider handles offline conflicts.

## Actions and remote input

Use **Desktop actions → New macro**. Add steps, reorder with the arrow, then save. Assign the name to a Macro tile. Tap runs the main steps. An optional second sequence alternates with the first. Holding for 550 ms selects the hold sequence. Stop interrupts waits and prevents further steps. It cannot undo completed changes. Lock and sleep request confirmation. Macro execution requires HTTPS. The local actions.json stores values in plain text. Do not use it for secrets.

Use a full path for a file or folder. Apps use a Mac application name or a Windows path. Keyboard shortcuts use key names joined by +. Paste replaces the clipboard. The Mac microphone toggle restores input at 50%. Brightness uses supported Windows displays. System permissions and foreground focus matter. Pomodoro starts a 25-minute interval. Break starts a separate five-minute interval. Reset clears the stopwatch and countdown.

Under an approved device, grant **Touchpad & keyboard** only to a trusted controller on HTTPS. It can click and enter text into the active window. Open the same tool on the phone. Drag to move, use two fingers to scroll, or enable motion tracking. Disable it on the computer to withdraw access.

## Extensions and integrations

Copy a reviewed JSON file such as [actions.json](../examples/actions.json) to `~/.pocketdeck/extensions/` and restart. Version 1 extensions are declarative sequences of supported desktop steps. Each unique alphanumeric ID maps to a name and three lists named tap, off and hold. Each step is a pair of strings. Invalid packs or conflicting IDs prevent loading. Reuse IDs across computers to share compatible tiles. Keep credentials outside JSON.

| Integration | Desktop setup |
| --- | --- |
| SmileyyHub | Enter an installed module ID such as fastqr. PocketDeck opens the entry recorded by the local Hub manifest. |
| OBS Studio | Local WebSocket server on 4455 and POCKETDECK_OBS_PASSWORD. Enter a scene, microphone input, or Scene name followed by a vertical bar and source name. Recording is a toggle. |
| Home Assistant | POCKETDECK_HA_HOST is a trusted HTTPS hostname with optional port. Set POCKETDECK_HA_TOKEN in the desktop environment. Enter a light, switch, fan or scene entity ID. |
| Hue | Use the Home Assistant Hue integration and a light entity ID. |
| Spotify | Playlist links open in the registered handler. For playback and the Now playing tile supply POCKETDECK_SPOTIFY_TOKEN with playback read and control permissions and an active player. Replace expired tokens manually. Artwork loads from Spotify. |
| Discord | Mute and deafen send standard shortcuts to the foreground application. |
| Obsidian | Create or open a named note via the registered URI scheme. |

No integration requires a PocketDeck account. Services may require accounts, permissions, subscriptions or a running desktop app. Environment variables must reach the launched process. Login launch reuses the current command-line options except the settings flag. Use absolute paths. The audio and hardware widgets show a dash when a sensor is unavailable.
