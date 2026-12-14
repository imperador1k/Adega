# ADEGA Mobile v0.4 — Performance pilot

Status: development; domain checks passed on JVM. Android build and hardware timing pending.

## Decisions
- Preserve the validated Core v0.5 Linux pilot and API, SQLite and SSH loopback deployment. No changes to the Acer.
- Pointer pump: schedule immediately when idle, minimum 25 ms between request scheduling starts (theoretical 40 Hz, actual depends on transport and server). No busy polling by the pointer pump; completion schedules the next pending event. Existing bounded lossy buffer and single in-flight HTTP operation retained. Heartbeat gets priority; no replay of stale commands. Pending commands cancelled on loss of control/tab/background.
- Sensitivity defaults to 175%, range 50–400% in 25% steps. No claimed change to physical display latency.
- Display an exponentially smoothed HTTP request duration, not finger-to-screen delay. First sample is unfiltered.
- Fixed-length JSON POSTs. REST and per-command X11 subprocess remain potential bottlenecks; WebSocket and persistent input adapter deferred until measurement.
- Explicit connection selection on login: emulator 10.0.2.2 or physical device USB 127.0.0.1. No discovery, LAN HTTP, automatic fallback or production security claim. Only debug application is enabled. Both destinations must reach the trusted SSH tunnel on Windows. Use test credentials only. Never connect an untrusted ADB host. End test session and remove adb reverse after testing.

## Test procedure
1. Keep the existing Acer pilot and Windows SSH tunnel running. Do not initialize the database or start another server.
2. Log out of the old app; overlay v0.4 Android ZIP into project root. Retain targetSdk 37, Gradle and backend. Build `./gradlew.bat :app:assembleDebug`.
3. Emulador mode is default. Log in using Acer test account; confirm device switch if necessary. Acquire control. Compare motion at 100% (same as prior default) and 175%. Check response duration while moving for 10 seconds. Test click, scroll, release and reacquire. Confirm pending input stops on tab change or background, with at most an already-authorized in-flight request.
4. For USB: enable Developer options / USB debugging, connect a trusted device using data cable, approve only your computer. Close emulator or specify serial with `adb -s SERIAL reverse tcp:8766 tcp:8766`. Select physical device in Android Studio and run debug app; choose Telemóvel USB on login. Verify actual motion and duration. Log out on the emulator before switching. Remove mapping with `adb -s SERIAL reverse --remove tcp:8766` and disable USB debugging if no longer needed.
5. Rollback: restore Android files from real-pilot-v01 ZIP; leave Acer unchanged.

## Validation
61 existing and new pure Kotlin checks executed; 11 new checks cover rate scheduling, connection selection and initial latency state. No Android SDK/build or hardware performance measurements in authoring environment. No backend tests rerun because backend unchanged. The USB method is a supervised development path, not standalone wireless operation. Production TLS, pairing and input streaming still pending.
