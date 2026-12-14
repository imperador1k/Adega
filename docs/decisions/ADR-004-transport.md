# ADR-004 — REST and live input transport
Status: proposed · 2026-12-14

REST JSON for coarse actions and lifecycle operations; WSS candidate for pointer and state sync. Existing Flask/Waitress remains PoC; initial v2 Flask adapter is loopback-only. Do not assume Waitress supports WebSockets. Evaluate single ASGI service vs compatible WebSocket server; decide before live input implementation. Keep domain service independent of transport. Avoid separate microservices; authentication, control generation and dispatch fencing must be shared. Validate latency on actual Wi-Fi. Browser guest HTTPS and native trust bootstrap remain open. No external access by default.
