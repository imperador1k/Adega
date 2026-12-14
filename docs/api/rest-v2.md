# ADEGA — REST API v2 contract (draft)
2026-12-14. Base `/api/v2`. JSON UTF-8. All dates in UTC epoch seconds. IDs opaque. Authentication uses `Authorization: Bearer <token>` for native clients. Network deployment requires TLS. No credentials in query strings. Implemented below means source exists, not yet deployed. The loopback Flask adapter is not yet runtime-tested.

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

## Planned endpoints (not implemented)
| Method | Path | Permission / semantics |
|---|---|---|
| GET | /status | authenticated; current controller, gathering, capabilities; minimal guest view |
| GET | /devices | permanent account, own devices |
| DELETE | /devices/{id} | own registered device; revoke sessions and leases |
| POST | /auth/reconnect | trusted device proof; never silently replace different active device |
| POST | /control/acquire | Owner/Admin; available lease or permitted preemption; 409 otherwise |
| POST | /control/release | holder or authorised revoker |
| POST | /control/heartbeat | current lease and generation; renew watchdog |
| POST | /control/request | eligible guest, no lease granted automatically |
| POST | /control/requests/{id}/approve | Owner/Admin within hierarchy; explicit delegation |
| POST | /actions | authenticated current controller; allowlisted action, generation and validated args |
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
