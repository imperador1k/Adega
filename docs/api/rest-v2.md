# ADEGA — REST API v2 contract (draft)
2026-12-14. Base `/api/v2`. JSON UTF-8. All dates in UTC epoch seconds. IDs opaque. Authentication uses `Authorization: Bearer <token>` for native clients. Network deployment requires TLS. No credentials in query strings. Implemented below means source exists, not yet deployed. Identity login/logout were manually validated on Windows by the project developer. The developer confirmed v0.4 validation on Windows. v0.5 HTTP tests must be rerun there.

## Implemented identity slice
| Method | Path | Auth | Result |
|---|---|---|---|
| GET | /health | none | 200 status/version/scope |
| POST | /auth/login | password | 200 new session; 409 explicit switch required |
| GET | /auth/me | bearer | 200 account_id, device_id, role, display_name, session_id, expires_at |
| POST | /auth/logout | bearer | 204, invalidates session and associated lease |
| GET | /audit | Owner | 200 events (latest 100) |

Login body for new device: `{"account":"owner","password":"<password>","device_label":"Phone"}`. For registered device provide `device_id`, `device_credential` instead of label, alongside account and password. Account IDs `owner` and `admin` are stable bootstrap IDs, not user-entered display names. If a valid login conflicts, 409 `SESSION_ACTIVE` with `active_session_id`; ask user to confirm; submit same login with `replace_session_id` matching that ID. A changed session cannot be replaced with a stale confirmation. Do not automatically retry with a new ID. Success: `session_id`, `access_token`, `expires_at`, `device_id`, `role`, `display_name`, and on first registration only `device_credential`. Do not automatically obtain control. An already registered device still requires a password in this milestone.

Errors: `{"error":{"code":"UNAUTHENTICATED"}}`. 400 malformed payload; 401 invalid credentials/session; 403 forbidden; 409 conflict; 429 rate limited. Flask HTTP errors use HTTP_<status>. No secrets returned in errors. 409 SESSION_ACTIVE is returned only after valid credentials and device proof where applicable. 8 KiB request limit. No CORS enabled. `Cache-Control: no-store`. Development rate limit is global and in-memory; production policy pending.

## Implemented control slice (v0.3-dev, permanent accounts only)
| Method | Path | Semantics |
|---|---|---|
| GET | /status | Bearer; current lease role/generation/deadline or null; in_control flag |
| POST | /control/acquire | Bearer; no body; explicit acquire or Owner preemption; 409 CONTROL_BUSY for Admin vs Owner |
| POST | /control/heartbeat | Bearer; JSON {"generation":1}; renew matching lease, capped by session expiry |
| POST | /control/release | Bearer; JSON {"generation":1}; current holder only; return empty control state |

All successful control calls return 200 with `controller` (null or object with role, generation, deadline), `in_control` and `heartbeat_interval` (10 seconds). Heartbeat/release reject stale leases with 409 STALE_CONTROL; invalid generation gets 400 INVALID_GENERATION. Deadline 30 seconds; repeated acquire while already holding does not renew or generate another lease. Expiry is enforced on access and by a periodic watchdog in v0.5. Startup invalidates prior lease. Guest delegation, non-holder revocation and monotonic live-input timing remain planned. No new SQL migration. Existing identity session and database remain intact. One development process only.

## Implemented remote preview (v0.4-dev)
`POST /actions` with bearer token and JSON `{"generation":1,"action":"pointer.move","args":{"dx":12,"dy":-3}}` returns `{"status":"accepted","mode":"simulation","action":"pointer.move","generation":1,"executed":false}`. A successful response means validation and inert dispatch only. The caller must be the current permanent-account controller. See remote-engine.md for the full allowlist. Simulation performs no Linux operations. Power commands, drag and WebSocket are not implemented. In v0.5 the default health reports version 0.5-dev, scope identity-control-preview and mode simulation. The control endpoints retain their previous contract.

## Linux pilot (v0.5-dev)
Explicit `serve --linux-pilot` enables an X11/PipeWire adapter only in a local graphical Linux session, under a non-root account. Health reports scope `identity-control-linux-pilot` and mode `linux-pilot`. Action responses include `dispatch: dispatched` (subprocess succeeded; `executed: true`, not proof of GUI effect) or `dispatch: launched` (`executed: false`, process started but GUI not verified). 503 adapter errors omit command arguments. No automatic retries. The one-second watchdog expires leases even without requests. No continuous held input, drag, production TLS or network binding. See `linux-pilot.md`.

## Planned endpoints (not implemented)
| Method | Path | Permission / semantics |
|---|---|---|
| GET | /devices | permanent account, own devices |
| DELETE | /devices/{id} | own registered device; revoke sessions and leases |
| POST | /auth/reconnect | trusted device proof; never silently replace different active device |
| POST | /control/request | eligible guest, no lease granted automatically |
| POST | /control/requests/{id}/approve | Owner/Admin within hierarchy; explicit delegation |
| POST | /gatherings | Owner/Admin; one active gathering |
| POST | /gatherings/{id}/end | Owner/Admin; atomic end, idempotent |
| PATCH | /gatherings/{id}/party | Owner/Admin; enabled boolean |
| POST | /guest/requests | visitor; name, active gathering; returns private request handle once |
| POST | /guest/requests/status | request handle; polling, no secrets in URL |
| GET | /guest/requests | Owner/Admin; pending list |
| POST | /guest/requests/{id}/approve | Owner/Admin; permissions, optional expiry |
| POST | /guest/requests/{id}/reject | Owner/Admin |
| POST | /guest/redeem | approved handle, one-time exchange for session |
| GET | /guests | Owner/Admin; active guest access |
| PATCH | /guests/{id} | Owner/Admin; permission/expiry change |
| DELETE | /guests/{id} | Owner/Admin; revoke access and lease |
| GET | /music/requests | permitted participant; Party Mode rules |
| POST | /music/requests | permitted participant; title, artist; local queue only |
| PUT | /music/requests/{id}/vote | one vote per participant; idempotent |
| DELETE | /music/requests/{id}/vote | remove own vote |
| PATCH | /music/requests/{id} | Owner/Admin moderation |
| POST | /system/power | Owner only; separate explicit confirmation protocol TBD |

### Planned live control transport
Authenticated WSS connection; each input message includes lease generation and sequence. Pointer delta, click, button press/release, scroll and text are typed message variants with bounds. Never send shell strings. Heartbeats renew lease; disconnect releases held buttons/keys. Coalesce motion, reject old generation, never silently queue while offline. WSS auth handshake, message size limits and rate limits must be specified after transport selection. No unencrypted credentials or raw input. REST remains suitable for launch/volume commands; the action acknowledgement distinguishes acceptance from process success. Do not automatically retry non-idempotent actions. Owner/Admin access alone is insufficient without current control lease. Guest actions require both lease and specific safe permission. Administrative and social calls do not require a lease. No push notifications.
