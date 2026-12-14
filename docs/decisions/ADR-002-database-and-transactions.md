# ADR-002 — SQLite and transaction boundaries
Status: proposed design baseline · 2026-12-14

## Context
One Acer, one backend, few concurrent clients. ADEGA must operate without Internet and enforce session and controller exclusivity despite racing requests.

## Decision
SQLite with versioned SQL migrations, foreign keys enabled per connection, partial unique indexes for exclusivity, explicit transactional lifecycle operations and a single serialized control executor. Persist identity, grants, sessions, gatherings, leases, music requests and important audit events. Do not persist high-frequency mouse input. Use a normalized permissions table and action catalogue. Guest control requests are persisted as a separate entity to support UC-10.

## Alternatives
JSON files lack appropriate transactional integrity; a separate PostgreSQL server adds administration and resource costs; distributed locks or Redis are unnecessary for one process and screen. These are deferred/rejected for the current scope.

## Consequences
SQLite constrains structure but cannot enforce all runtime authorization or external effects. Application services must validate expiry, parent states and permissions, perform atomic lifecycle changes and serialize OS dispatch. Keep transactions short. Test race conditions in later integration tests. Recovery, password hashing, trust bootstrap and guest data retention remain open. Never deploy this migration over the working prototype; start with a separate development database.
