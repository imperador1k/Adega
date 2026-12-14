# ADEGA Remote Engine — v0.4 development preview

Date: 2026-12-14. This is a cumulative development update from v0.2.1 / v0.3. Extract at the project root, replace matching source files only. Stop the old development server first. No database migration or init is needed. The Acer's existing service is not modified. Keep the new Flask server on 127.0.0.1:8766.

## Architecture
REST action -> strict payload validation -> IdentityService transaction -> ControlManager._require -> PreviewAdapter -> simulation response. The transaction serializes validation and inert dispatch with session/control changes. Do not replace the inert adapter with a blocking system operation without redesigning this boundary. No events are retained or logged by the adapter. The test spy is an in-memory fixture only. No shell command is accepted. Only Owner/Admin with the current lease and matching generation can send a valid action. No actual OS input is sent.

## Action protocol
All messages have exactly `generation` (positive signed 64-bit integer), `action` (string), and `args` (object). Bounds are provisional. Integers exclude booleans. Unknown names or extra arguments rejected.

| Action | Args |
|---|---|
| pointer.move | dx, dy: integers -200..200 |
| pointer.click | button: left/right; count: 1 or 2 |
| pointer.scroll | steps: nonzero integer -10..10; positive means up |
| keyboard.key | key: Up, Down, Left, Right, Return, Escape, BackSpace, Tab, space |
| keyboard.text | text: 1..256 printable Unicode characters |
| app.launch | id: spotify, youtube, kodi, steam, lutris, retroarch, rtp, radio |
| app.home | empty object |
| audio.volume | delta: nonzero integer -10..10 percentage points |
| audio.mute | empty object (future toggle) |
| media.transport | operation: play_pause, previous, next |

HTTP 200 returns status accepted, mode simulation, action, generation and executed=false. No text or args echoed. HTTP 400 invalid payload, 401 invalid session, 409 stale or absent control. A valid action does not extend the lease; heartbeat separately every 10 seconds, lease TTL 30 seconds. No automatic replay. No real cursor movement, app switch/launch, audio or keyboard yet. No drag or held buttons until independent watchdog and cleanup are implemented. No shutdown. Guest control is deferred. No WebSocket or TLS yet; localhost only.

## Verification
From the Windows project root: `.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v`. Expected 76 tests, OK without skips if Flask installed. In Linux, 67 passed, 9 HTTP tests skipped because Flask absent; Windows and HTTP execution pending. The health endpoint must show 0.4-dev / identity-control-preview. The previous v0.3 ZIP already contained the correct version string; seeing 0.2-dev suggests an old process or source path, not a confirmed bug in the server version constant. Do not rerun init.

## Next
Design real dispatch synchronization, bounded queues, lease-generation fencing, disconnect watchdog and input cleanup; test X11 and audio adapters on Acer; implement encrypted transport before LAN deployment. Low-frequency REST preview is not a validated low-latency touchpad transport. No claims of physical execution or production readiness.


## v0.5 development extension
The original preview remains the default. See `linux-pilot.md` for the opt-in adapter and watchdog. The actual X11/PipeWire execution and latency are not validated on hardware.
