# Identity milestone — integration instructions
2026-12-14 · Development only

Merge this delta into the root that already contains backend/migrations/001_initial.sql and backend/tests/test_schema.py from the previous package. No existing files should be replaced. If that root is the Android Studio project, leave Gradle files untouched. Run from that root:

```
python -m unittest discover -s backend/tests -v
```

The 14 previous schema tests and 16 new identity tests were executed in a temporary environment and passed. The Flask HTTP adapter was syntax checked only (Flask unavailable in the test runtime). Test it locally on the Acer or Windows before considering any deployment. No guest or control endpoints exist yet. No production service or database modified. Never copy real passwords, tokens, databases, logs or access-code into the repository. Use a disposable test password, not your actual account password. Default development database is outside the project at ~/.adega-dev/identity.sqlite3; on POSIX the CLI uses umask 077. No automatic deletion or overwrite. Do not commit any custom database path.

On Windows, if Flask is not installed, create a venv outside the repository or add it to .gitignore and install Flask in it. Run `python -m backend.core_v2.server init`, enter two different passwords (12–128 characters), then `python -m backend.core_v2.server serve`. From another terminal `curl.exe http://127.0.0.1:8766/api/v2/health`. On Acer Flask already installed: same Python commands, but only after copying the entire relevant backend folder to a separate directory; no changes to ~/adega2/remote. Access via SSH port forwarding if needed, not LAN binding. Ctrl+C stops the development server. Don't configure systemd for v2 yet.

## Current limitations
Only identity service and read-only audit API implemented. No refresh/device revocation endpoints, no automatic discovery, TLS, lease acquisition, watchdog, input or guests. Session expiration is checked on access; stored status cleaned during successful login; no background cleanup. Failed-login audit aggregation and retention not yet implemented. Global in-process limiter is for loopback testing only. Existing schema guarantees unique rows; full control races and OS dispatch remain future work. The initial prototype permits only permanent accounts and no commands. Flask development server is explicitly loopback-only. Security review and Android trust decisions remain pending. PlantUML files are source drafts; not rendered here.
