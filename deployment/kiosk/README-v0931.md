# ADEGA v0.9.3.1 — Compact return

Incremental update over v0.9.3. Copy launcher.py and app_windows.py to /opt/adega-kiosk-pilot/ with root ownership. Close open apps and restart the launcher with Alt+F4. Existing session.py and backend remain unchanged.

The overlay uses a compact label, 12px text and smaller padding. Window monitoring now runs every 200ms instead of 600ms (only calls wmctrl with an active app). Explicit close uses a 200ms settling interval, and external close 400ms. Real closure time depends on the application; windows are not force-killed. Some apps replace windows during startup and may need a longer settling interval.

## Optional Firefox policy (not installed automatically)

firefox-allowlist.example.json is a sample Mozilla WebsiteFilter policy. It permits navigation to the listed entertainment sites, denies other URLs and disables several browser configuration tools. It is not a network firewall. It can affect logins, external links and radio services. Test each site. A system-wide installation under /etc/firefox/policies/policies.json affects all users, including the maintenance account; never overwrite existing policy files. Do not copy it unless that temporary system-wide restriction is desired. Check about:policies in Firefox after restarting all its processes. Other browsers and applications are not restricted by this file. Guest arbitrary input remains disabled until session isolation is validated.

Validation: 19 Python unittest tests passed, including session supervisor and tracker timing checks. Both changed Python modules compile. GTK, Firefox policy enforcement, actual window closing latency and CPU usage are not tested on the Acer.
