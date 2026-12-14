# ADEGA Core v0.3 — Control Manager

Development slice, 2026-12-14. Builds on v0.2.1 (Windows hotfix). No schema migration; use the existing development database. The legacy Acer service is not affected.

The authenticated session and control lease are independent. `ControlManager` uses `IdentityService.transaction()` (`BEGIN IMMEDIATE`) to serialize state mutations against login, logout and device switching. The unique partial index remains a second barrier to concurrent leases. OWNER may preempt ADMIN; ADMIN cannot preempt OWNER. No guest code yet. Acquiring repeatedly while already holding returns the same lease without extending it. Releasing is restricted to the holder with matching generation. All new leases receive a monotonically increasing database generation. Heartbeat every 10 s, nominal TTL 30 s, capped by the session's expiry. Logout and confirmed device switch already end the lease in the identity service. Startup clears any surviving lease. Timeout is checked during control operations; expiration cleanup is lazy, not a running watchdog. Errors roll back the transaction; expired leases are logically invalid even when a rejected call rolls back cleanup. Successful status/acquire persists the cleanup. UTC wall clock is used for this persisted development slice; a monotonic timer and independent held-input watchdog are required before actual desktop input.

Audit records acquisition, explicit release, preemption, timeout and server restart where applicable. No tokens or input content. Existing identity audit handles session termination. No notifications.

## Verification

Run `python -m unittest discover -s backend/tests -v` with the project virtual environment. Baseline 33 tests plus 18 ControlManager tests plus 5 Flask test-client tests. Flask tests skip if Flask is absent. No real desktop calls, no HTTPS/WSS, no LAN deployment, no guests. Run one loopback dev server only. Stop the old dev server before replacing server.py. Do not initialize the database again.

## Next

Implement typed entertainment and input actions, explicit allowlists and Linux adapters with fake adapter tests. Serialize dispatch and transfer/logout/expiry under one shared authority; checking a lease then asynchronously dispatching is unsafe. Add real watchdog and input release, validate permissions at dispatch, choose WebSocket transport, add TLS/trust and retire the legacy PIN path before guests. Do not treat lease generation as a secret or substitute for authentication. Raw mouse/keyboard remains Owner/Admin only; OS-level bypass caveats remain.
