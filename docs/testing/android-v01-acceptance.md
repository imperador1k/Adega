# Mobile v0.1 acceptance checklist

## Setup
Stop any old server on 8766. Wait for 96 backend tests to complete. Start `.\.venv\Scripts\python.exe -m backend.core_v2.server serve` (no `--linux-pilot`, no `init`). On Windows, `Invoke-RestMethod http://127.0.0.1:8766/api/v2/health` should show `0.5-dev`, `simulation`. Keep it running.

Before merging the ZIP, commit or back up Android sources; verify `app/src/main/java/pt/adega/mobile/MainActivity.kt` and the manifest activity/package. If your project uses a different package, do not overwrite. If a debug manifest exists, merge its permission and network config rather than losing custom entries. Extract to project root. Do not replace Gradle or main manifest. Build debug (`.\gradlew.bat :app:assembleDebug`), create/start an emulator in Device Manager, select app/debug and Run.

## Manual checks (not executed yet)
1. Owner test login opens home; no control granted by login alone.
2. Acquire control; catalog buttons enable. Spotify returns `Comando aceite (simulação).` The Acer must not launch anything.
3. Remote move, click, scroll, text, navigation, volume and play/pause each return simulation acknowledgment.
4. Release; commands disable. Sign out from settings; login screen reappears.
5. Admin login works. To check owner priority, run another emulator or existing HTTP test client with a separate account: admin holds control, owner acquires, admin cannot send old generation or preempt owner. Do not use same account on two devices without explicit switch.
6. Existing same-account session requires explicit confirmation, with password re-entry. Cancel keeps old session. Confirm invalidates old session; old client should be rejected on next request.
7. Background the controlling app for over 35 seconds; return and refresh; control must no longer be held (allow for final in-flight heartbeat). Never auto-acquire.
8. Stop Flask; refresh shows connection error, action buttons disable. Restart Flask and refresh; no silent action replay.
9. Wrong password reports invalid credentials. Do not repeatedly test against rate limiter (10 attempts/min in development).
10. Release build (optional) has no usable development UI; verify debug network configuration is absent.

Pure Kotlin model checks (optional, if kotlinc installed): compile `app/src/main/java/pt/adega/mobile/domain/Models.kt` and `tools/mobile-checks/ModelCheck.kt` with `-include-runtime -d model-check.jar`, then `java -jar model-check.jar`. Expected `9 model checks passed`. Do not commit generated JAR.
