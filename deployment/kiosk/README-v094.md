# ADEGA v0.9.4 — Restricted Entertainment (pilot)

Install from the owner SSH session. Close Firefox in the kiosk first. The installer copies the installed native Arch Firefox into a root-owned directory, adds a per-installation enterprise policy and does not change the normal system browser. It refuses to proceed if a global Firefox policy exists. Copying needs extra disk space; check `du -sh /usr/lib/firefox` and `df -h /opt` first. Refresh this copy after EVERY Firefox package update, with the kiosk browser closed. This is a pilot, not an OS security boundary.

From the Windows repo: `scp .\deployment\kiosk\launcher.py .\deployment\kiosk\install_restricted_browser.py .\deployment\kiosk\firefox-policies.json imperador1k@192.168.1.88:~/kiosk/`

On Acer:
```
cd ~/kiosk
sudo python install_restricted_browser.py
sudo cp /opt/adega-kiosk-pilot/launcher.py /opt/adega-kiosk-pilot/launcher.py.v0931.bak
sudo install -m 0644 launcher.py /opt/adega-kiosk-pilot/launcher.py
```
Restart launcher with Alt+F4. Check YouTube search and playback, external website links, RTP, radio, SIC and TVI. Some login flows or embedded players may need additional narrowly scoped exceptions. Check normal Firefox in maintenance remains unrestricted. No other browsers or external links in native applications are restricted by this policy. Never enable unrestricted guest remote input yet. Keep remote backend disabled during kiosk pilot.

Rollback: close browser and restore `sudo cp /opt/adega-kiosk-pilot/launcher.py.v0931.bak /opt/adega-kiosk-pilot/launcher.py`; Alt+F4. The restricted copy may remain unused. No accounts or credentials changed.

26 unit/static tests pass (`python -m unittest discover -s tests -v`). No real Firefox, GTK or Arch installation test in build environment.
