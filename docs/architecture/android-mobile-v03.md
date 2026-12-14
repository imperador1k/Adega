# ADEGA Mobile v0.3 — Session recovery and two-finger scrolling

2026-12-14. Cumulative mobile update. Requires Core 0.5-dev in simulation on Windows loopback. No changes to backend, accounts, database, Gradle or production deployment. SDK 37 debug permission fix retained.

## Session replacement
Login conflict (SESSION_ACTIVE) retains the backend's active session ID for explicit confirmation. The UI explains that the previous session and lease are revoked; the user re-enters the password. No automatic takeover, stored credentials or change to the API. A closed app may leave its previous session active for up to the configured session lifetime. The owner and administrator may each have one active session; only one lease can exist globally.

## Gestures
The existing one-finger motion and tap are retained. Exactly two pressed pointers switch to scrolling for the remainder of that gesture. The mean vertical movement in dp is accumulated in 24 dp increments. Upward finger movement sends negative scroll steps, corresponding to scrolling down the page on X11. Changes to finger membership reset the fractional scroll accumulator; no click or pointer movement after multi-touch until all fingers lift. More than two pointers or a consumed gesture cancel queued input. The existing bounded buffer coalesces scroll steps to +/-10; pending motion precedes scroll, and incompatible later input can be dropped. Switching gesture mode clears queued motion; already transmitted commands cannot be withdrawn. REST remains single-flight, approximately ten requests per second, with heartbeat priority. No drag, persistent sessions, WebSockets or real Linux commands in this release.

## Validation
Pure Kotlin checks: 9 original model checks, 13 original pointer checks and 14 new scroll checks passed. Compose compilation and gesture runtime not verified in the authoring environment. Android 17 permission and login were reported working by the user before this release; touchpad integration still needs acceptance testing. Physical-device testing must wait for secure transport; do not bind Flask to all interfaces.
