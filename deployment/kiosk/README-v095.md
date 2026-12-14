# ADEGA v0.9.5 — Kiosk Protection (pilot)

Incremental update over v0.9.4. Keep the existing launcher, restricted Firefox installation, its DRM configuration, database, TLS certificates and Android APK. The IP of the current hotspot is 10.70.29.213; neither this script nor the session configuration depends on the network address.

## Install

1. Close applications in kiosk, keep SSH and a physical keyboard/display available. Keep the remote backend stopped.
2. Verify `sudo -l -U adega-kiosk` reports no sudo privileges. Install `acl` if `getfacl` or `setfacl` is missing.
3. Transfer `protect_session.py` and `session.py` to `~/kiosk`. Run `sudo python ~/kiosk/protect_session.py check`. The check expects the native browser directories `/usr/lib/firefox` and `/opt/google/chrome`; stop if either differs. Then run `sudo python ~/kiosk/protect_session.py apply` and `sudo python ~/kiosk/protect_session.py status`.
4. Back up the installed session supervisor (`sudo cp -n /opt/adega-kiosk-pilot/session.py /opt/adega-kiosk-pilot/session.py.v094.bak`) and install `sudo install -m 0755 ~/kiosk/session.py /opt/adega-kiosk-pilot/session.py`.
5. Sign out via Maintenance and log back into ADEGA (Kiosk Pilot). Alt+F4 alone restarts the launcher, not the supervisor.
6. Test browser playback including DRM, Spotify, other apps, Alt+F4, Alt+Tab, Alt+F9, Super+D, Alt+F2 and Maintenance. Ensure the maintenance session is accessible only through Linux login. No Android tests yet.

## Rollback

Use SSH: `sudo python ~/kiosk/protect_session.py rollback` and `sudo install -m 0755 /opt/adega-kiosk-pilot/session.py.v094.bak /opt/adega-kiosk-pilot/session.py`. Sign out and back in. The previous supervisor does not reset shortcut preferences; the custom Xfwm shortcuts stay in the kiosk user's xfconf profile until reset/restored there. No files in the personal account are changed except the ACL on its home directory. ACL rollback restores the original snapshot; if package or directory permissions changed since applying, review before restoring it.

## Boundaries

ACLs deny directory traversal to adega-kiosk for the original Firefox, Chrome and the owner's home. This does not deny any other browser installation, existing open file descriptors, other copies of private files, or unrestricted web content in Steam/Kodi/other clients. Package updates can replace ACLs; run status after updates. The restricted copy still needs regular security updates; preserve the DRM policy when reinstalling it. Shortcut changes are ordinary per-user preferences and are not an OS security boundary. Do not grant arbitrary guest input yet. Future work: isolate privileged backend and its secrets from the kiosk user, bind input to the active kiosk session, deny input during maintenance, and test the permitted applications including their external links/file dialogs. No autologin change in this release.

## Tests

`python -m unittest discover -s tests -v` on the cumulative source tree: 33 passed, including 7 new tests. The ACL and xfconf commands were mocked; physical Arch/LightDM validation is required.
