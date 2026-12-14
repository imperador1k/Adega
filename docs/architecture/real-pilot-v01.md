# ADEGA — Real hardware pilot (v0.1)

Temporary debug-only client; backend v0.5 unchanged. No LAN HTTP listener, no router forwarding. SSH local forwarding transports emulator traffic to the Acer's loopback API. Both computers and the emulator must be trusted. This is not a production TLS solution. No guest access or direct physical-phone support.

## Install on Windows
Stop the Windows Flask server with Ctrl+C. Extract the cumulative ZIP into the existing Android project. Preserve Gradle files and the existing development database. Keep targetSdk 37, allow local network permission, then rebuild and run the debug app. The client deliberately accepts only linux-pilot health and action responses; reinstall Mobile v0.3 to return to simulation.

## Acer (existing SSH account, no sudo)
Transfer this ZIP to the Acer home directory via SCP. Extract to a new directory `~/adega-pilot-v01` (do not overwrite the old launcher). On Acer:

```sh
mkdir -p ~/adega-pilot-v01
/usr/bin/python -m zipfile -e ~/adega-real-pilot-v01.zip ~/adega-pilot-v01
cd ~/adega-pilot-v01
/usr/bin/python -c 'import flask; print("Flask OK")'
/usr/bin/python -m backend.core_v2.server init --db "$HOME/.adega-pilot/identity.sqlite3"
```

Initialize only once; use unique test passwords, not real passwords. This is an independent database, never copy or overwrite the Windows database. The previous graphical session must be running, with the X11 display and audio environment imported into the user systemd manager by the existing XFCE autostart script. Check display/audio first using the same environment as the pilot service:

```sh
systemd-run --user --wait --pipe --collect --working-directory="$HOME/adega-pilot-v01" /usr/bin/python -c 'from backend.core_v2.linux_adapter import LinuxAdapter; LinuxAdapter().preflight(); print("X11/audio OK")'
```

Stop the legacy remote service so it cannot bypass control ownership, then start the transient pilot service:

```sh
systemctl --user stop adega-remote.service
systemd-run --user --unit=adega-pilot --collect --working-directory="$HOME/adega-pilot-v01" /usr/bin/python -m backend.core_v2.server serve --linux-pilot --db "$HOME/.adega-pilot/identity.sqlite3"
curl http://127.0.0.1:8766/api/v2/health
```

Check unit log on failure: `journalctl --user -u adega-pilot -n 40 --no-pager`. The health response must be `linux-pilot`. Do not start a second pilot or legacy remote concurrently. External controls, physical keyboard and mouse remain independent.

## Windows tunnel
With the local Flask stopped, open a separate PowerShell terminal:

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8766:127.0.0.1:8766 imperador1k@192.168.1.88
```

Leave terminal open. Check in a second terminal: `Invoke-RestMethod http://127.0.0.1:8766/api/v2/health`. Check the emulator at 10.0.2.2:8766. Use Acer test credentials. Confirm pointer moves before clicking, test audio and launching Spotify; process launch acknowledgement is not proof of actual application startup. Never send passwords with remote keyboard. Only use in a supervised session. Stop before rebooting or leaving the machine.

## Rollback
Logout in app, then on Acer `systemctl --user stop adega-pilot.service` and `systemctl --user start adega-remote.service`. Close the tunnel with Ctrl+C. Restore Mobile v0.3 ZIP if returning to Windows simulation; restart local Flask if desired. Neither previous database nor launcher modified. Pilot DB can remain private outside the repo. No autostart configured for pilot.

## Validation
14 pure Kotlin protocol checks; full Android build and real hardware remain unverified. Backend is identical to v0.5. No drag/held input, WebSockets, direct phone or production guest support. Test actual action effects and check error logs; do not assume success from health alone.
