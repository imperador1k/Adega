# ADEGA Core v0.5 — Linux adapter and lease watchdog
Status: development; not production-ready. No migration or existing database changes.

## Design
The same API/identity/control layer dispatches a typed allowlist to either PreviewAdapter or LinuxAdapter. The Linux adapter uses fixed argv lists, without shell or sudo, to run xdotool and pactl. Application commands are the fixed IDs and targets of the original remote. Volume is clamped to 0–100 percent (the highest channel is used as the reference; this pilot sets all channels equally). The launcher fallback uses /usr/bin/python, not the Flask virtual environment. Application launch receipt confirms process creation, not successful GUI startup.

A BEGIN IMMEDIATE transaction serializes validation and bounded dispatch against control transfer, logout and session switching. Each synchronous subprocess has a 1.5-second timeout; two-step volume/home may use two subprocesses. This intentionally trades contention for simple fencing in a low-rate single-process pilot. It is not the final high-rate input design. The future WSS input executor should use a bounded queue and explicit fencing, rate limits and motion coalescing. A process may already have caused a side effect before an error or failed DB commit; never automatically retry non-idempotent input. The system clock is still used for deadlines; monotonic handling is pending.

The lease watchdog checks expiration every second while the CLI server runs. Lease TTL remains 30 seconds; heartbeat every 10 seconds. The thread stops on graceful shutdown. Startup invalidates outstanding leases. Actual held-input cleanup is NOT implemented: there is no press-and-hold or drag command, and a crash inside an X11 operation can still leave input state requiring physical recovery. Full mouse/keyboard access grants desktop-level privileges; dedicated shutdown is not implemented and restricting it in the API does not prevent OS-level shutdown via the GUI. Guests remain excluded. The real text pilot passes text via subprocess argv (temporarily visible to local processes); do not use it to enter secrets. Text logging and echoing are avoided by design. A safer native input mechanism is pending.

## Validation and runbook
Windows: stop Flask, merge ZIP at project root, run ` .\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v ` (96 expected, 9 HTTP tests require Flask). Start normal ` .\.venv\Scripts\python.exe -m backend.core_v2.server serve `. Health on 127.0.0.1:8766 reports 0.5-dev, simulation. Do not initialize existing DB again.

Linux pilot is deliberately not deployed by this package. For later on-device integration, use separate development DB, local non-root graphical X11 session, dependencies xdotool and pactl, and Flask in a virtual environment. The old remote must be stopped before exercising the real adapter to avoid parallel control bypass; restore it afterwards. Explicit command `python -m backend.core_v2.server serve --linux-pilot` binds loopback only. No public or LAN access, no port forwarding, no service installation. Hardware validation and the secure transport must precede deployment; only test credentials. Keep a physical keyboard/mouse available. Do not run as root. The adapter preflight checks DISPLAY, tool presence, and access to X11/audio. It cannot certify application availability or secure session isolation.

## Tests
Linux container: 96 discovered, 87 passed, 9 skipped (Flask missing), 0 failed. Adapter tests mock process execution; no X11/PipeWire commands actually run. Watchdog tests exercise real temporary SQLite, including a periodic sweep. Actual desktop and Windows results pending.

References: https://man.archlinux.org/man/xdotool.1.en ; https://man.archlinux.org/man/pactl.1.en
