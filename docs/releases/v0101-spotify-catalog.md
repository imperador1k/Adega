# ADEGA v0.10.1 — Spotify catalog (backend pilot)

Optional Personal-tier catalog search for the project owner. Requires active Spotify Premium and a valid Spotify developer app. The developer dashboard's access rules must be observed; no guest search or playback integration in this release. Existing manual social suggestions remain unchanged.

1. `bash install_spotify.sh stage` copies the catalog module only; no service restart.
2. From `~/adega-pilot-v06`, run `.venv/bin/python -m backend.core_v2.spotify_catalog configure` as `imperador1k`, not sudo. Enter the Client ID and Client Secret interactively. The latter is hidden; neither credential belongs in Git, the APK, or chat. Configuration is saved outside the project at `~/.adega-pilot/spotify.json` with mode 0600. The file is not overwritten automatically.
3. Run `.venv/bin/python -m backend.core_v2.spotify_catalog search "Daft Punk"` to verify actual API access. Search uses Portugal as market, up to 10 tracks; results are printed with Spotify links. No database or metadata persistence.
4. Optionally `bash ~/adega-v0101-patch/install_spotify.sh activate` installs the REST route and restarts the core/TLS services. The installer checks the exact v0.9.9 server file first. The route `POST /api/v2/social/spotify/search` accepts an existing Owner bearer session and JSON `{ "query": "Daft Punk" }`. Use via HTTPS only from a future Android screen; the private loopback HTTP remains a diagnostic boundary. Admin and guest are denied. No playback and no Android changes. The owner role assumes the developer account belongs to the ADEGA owner.
5. Rollback: `bash ~/adega-v0101-patch/install_spotify.sh rollback` restores the previous server code, leaving the optional catalog configuration private.

The 17 tests use a mocked Spotify upstream. No live credentials are available in the test environment. Flask integration and real API requests must be validated on the Acer. The Android UI, Spotify attribution artwork and permission-compliant access for additional Spotify accounts are later work. Spotify API access can change, and Personal is not intended for unrestricted guest access.

Official docs: https://developer.spotify.com/personal/documentation/web-api/concepts/access-tiers and https://developer.spotify.com/personal/documentation/web-api/reference/search
