# Acceptance checks

- Run the new tests using `python -m unittest discover -s backend/tests -p 'test_trusted_resume*.py' -v` in the project virtual environment. The two HTTP tests require Flask.
- Back up the existing `identity.py` and `server.py` before updating the Acer. Stop the TLS service and backend; copy the two new files; start backend and TLS. Check the existing health endpoint with the existing CA. Do not initialize a new database.
- Update the Android source, preserving the existing debug CA resource, Gradle config and SDK 37. Build and install on the same phone.
- On Wi-Fi login, select Lembrar este dispositivo. Force-stop the app from Android settings, open again without USB or Windows, and confirm the dashboard appears without a password. Control should not be acquired automatically.
- Turn Wi-Fi off, force-stop and reopen: no authenticated dashboard should be granted without a server check. Turn Wi-Fi back on and retry.
- Sign out while online; reopen: password required. Sign in again, then replace the session deliberately from another device using the same account. Reopening the first device must not silently take over.
- Do not use the actual accounts or change the system clock to test expiry; the unit tests advance a fake clock in a temporary SQLite database.
- After reboot of the Acer, check both permanent user services and Wi-Fi connection. The reboot remains a separate hardware acceptance test.
