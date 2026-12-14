# ADEGA v0.8 — Automatic startup (stage 1)

This incremental deployment change reuses the already validated v0.6 backend and v0.7 TLS gateway. No Android changes, credentials, database migrations, or certificate changes are included. Install only after a successful cable-free Wi-Fi test. The services are started in the existing XFCE graphical user session, not as root or as a system-wide daemon; the laptop must boot and log into XFCE. The graphical session provides DISPLAY/XAUTHORITY and the user audio environment. Do not enable linger as a substitute for graphical login.

## Install on the Acer

Copy `deployment/install_autostart.py` to `~/adega-pilot-v06/install_autostart.py` via SCP. Log out of the phone app before switching services. Run `python ~/adega-pilot-v06/install_autostart.py check`, then `python ~/adega-pilot-v06/install_autostart.py install`. The script refuses conflicting existing managed files, checks dependencies, certificate IP, database, and graphical environment, preserves the original legacy autostart, and stops the previous named units. It writes `adega-core.service`, `adega-secure-lan.service`, and an XFCE login entry. No password is requested or stored. The old PIN remote autostart is disabled to prevent bypassing the new controller rules.

Check `systemctl --user status adega-core.service adega-secure-lan.service --no-pager` and `curl --cacert ~/.adega-lan-tls/ca.pem https://192.168.1.88:9443/api/v2/health`. Check `ss -ltn | grep -E ':(8765|8766|8767|9443|9444)\\b'`: the two plaintext backend ports should be loopback-only, TLS ports on the certificate's private IP, and port 8765 should not be listening. Do not reboot until the Wi-Fi test succeeds. Reserve the existing IP on the router (DHCP reservation) before reboot if possible. Do not arbitrarily change IP or recreate the CA: the current APK trusts the existing CA and validates the certificate IP. On the final adega network, certificate and connection settings must be coordinated; automatic discovery and identity-based certificates are not implemented here.

## Failure and rollback

`journalctl --user -u adega-core.service -u adega-secure-lan.service -n 60 --no-pager` shows diagnostic logs. Restarting core can also close apps it launched, due to systemd process-group cleanup. `python ~/adega-pilot-v06/install_autostart.py rollback` removes only the managed configuration and restores the original legacy autostart. It does not start previous services. To return to the manual v0.7 pilot, stop `adega-remote.service` if it is active and recreate the two transient units using the commands from v0.6/v0.7. Legacy remote can start at the next XFCE login after rollback; never leave it running alongside Core. If a rollback or install partially fails, inspect the state marker at `~/.local/state/adega-autostart-v08/installed.json` and logs before changing files. No data migration is needed.

## Validation

Eight local Python tests exercised file generation, backup/rollback, ordering, conflict prevention, IP validation, missing units and Bash syntax. systemctl calls and file paths were mocked; no real Arch/XFCE boot or physical device was tested. The existing Flask development server is retained for the private pilot only. Production server hardening, device pairing, automatic discovery, drag gestures and guest access remain future work.
