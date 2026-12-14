# v0.6 acceptance

1. Stop the previous pilot only after preparing the new isolated directory and Python venv. Keep existing SQLite database; do not run init again.
2. Start with --linux-pilot --websocket. Confirm health and both loopback listeners. Forward 8766 and 8767 using SSH and ADB reverse. Confirm the same Owner and Administrator login and control priority.
3. Test pointer speed and response metric with one finger. Test tap, double tap, long press, two-finger scroll. Test live keyboard in an editor, including Enter and Backspace. Compare with v0.5.1 under equivalent network conditions. Test Spotify and volume (REST).
4. Release control and test no input is accepted. Test interruption of SSH while moving mouse; the UI must not replay commands on recovery. Reconnect then refresh/acquire. No drag or held buttons in this version.
5. Rollback: stop new service, restart old v0.5 pilot in original directory, restore v0.5.1 app sources. Existing accounts retained.

Local validation: 105 backend tests discovered, 96 passed, 9 Flask tests skipped (Flask not installed). Nine new WebSocket tests used real loopback sockets with simulated adapter; Kotlin standalone domain checks 120 passed. Android transport/Gradle and actual Linux hardware require user verification.
