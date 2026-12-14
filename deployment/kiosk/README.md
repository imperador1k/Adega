# ADEGA v0.9.2 — local kiosk pilot

This pilot uses a copy of the archived GTK launcher v0.2.0, not the live `~/adega2/main.py` (v0.2.1 may contain the legacy PIN dialog). Existing launcher, backend, TLS, databases and LightDM autologin are not changed. No remote commands are supported in the new session yet. Do not grant guest input or consider this a security boundary.

## Install on Acer (as imperador1k)

Extract the ZIP to a new directory, then run from deployment/kiosk:

```sh
bash check.sh
sudo useradd --create-home --user-group --shell /bin/bash adega-kiosk
sudo passwd adega-kiosk
sudo install -d -m 0755 /opt/adega-kiosk-pilot
sudo install -m 0644 launcher.py /opt/adega-kiosk-pilot/launcher.py
sudo install -m 0755 session.py /opt/adega-kiosk-pilot/session.py
sudo install -m 0644 adega-kiosk.desktop /usr/share/xsessions/adega-kiosk.desktop
id adega-kiosk
```

Keep SSH open. Confirm local keyboard and screen are available before changing graphical sessions. Stop existing remote services before logging out of the owner graphical session: `systemctl --user stop adega-secure-lan.service adega-core.service`. Use the graphical logout, select ADEGA (Kiosk Pilot) in LightDM, authenticate as adega-kiosk. If LightDM autologs into the old owner, or the new session fails, stop and investigate; do not change the default autologin blindly. Do not use Android during this pilot. Test applications and closing them. Alt+Tab returns to the launcher. Escape/F11 no longer exit the launcher; Alt+F4 closes and the supervisor normally restarts it. Maintenance · Sign out ends the graphical session; actual authentication is LightDM's responsibility. Select XFCE and imperador1k to return. Restart existing services if necessary. App profiles and user-installed Flatpaks do not automatically migrate.

## Rollback

Return to the normal graphical session first (use SSH to terminate only the pilot account if necessary: `sudo loginctl terminate-user adega-kiosk`). Then `sudo rm /usr/share/xsessions/adega-kiosk.desktop` and `sudo rm /opt/adega-kiosk-pilot/launcher.py /opt/adega-kiosk-pilot/session.py`; optionally remove the now empty directory using `sudo rmdir /opt/adega-kiosk-pilot`. Keep the account and home for later; no user data is deleted. Restart core and secure LAN from the original user's XFCE session. Original launcher is untouched.

## Validation and limitations

Six unit tests exercise the supervisor with simulated processes and compile the launcher; bash syntax verified. Real GTK, LightDM, X11, PipeWire, app launch and per-user installations must be validated on the Acer. This is not a hardened kiosk. In particular browser links/file dialogs, window manager shortcuts, filesystem permissions, local console and X11 need review. The owner's old autologin remains unchanged. Full guest touchpad stays disabled. Later, separate the backend credentials from the entertainment user and route input only to the active kiosk session; fail closed during maintenance.
