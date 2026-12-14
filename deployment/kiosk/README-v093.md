# ADEGA v0.9.3 — Application Manager

Incremental update for v0.9.2. Keep the existing session, LightDM and backend configuration unchanged. This pilot is local only.

## Install

From the already installed kiosk directory, with all launched apps closed and the original ADEGA launcher visible:

```sh
sudo pacman -S --needed wmctrl
sudo cp /opt/adega-kiosk-pilot/launcher.py /opt/adega-kiosk-pilot/launcher.py.v092.bak
sudo install -m 0644 app_windows.py launcher.py /opt/adega-kiosk-pilot/
```

Close the existing launcher with Alt+F4 on the Acer; the supervisor will restart it using the updated source. Do not do so with an external application open. There is no need to change the session or restart the computer. Open YouTube, click the top-right overlay, confirm the browser closes and ADEGA returns. Test Kodi and Steam separately. The button requests a normal window-manager close; confirmation prompts may still need user interaction. While an app starts, the button cancels its own process group if no new windows are visible. No broad process killing is used. Steam or other applications may keep background processes; this update manages visible windows, not all descendants. The window tracker assumes one application at a time and the dedicated kiosk display; newly appearing windows are inferred from a snapshot, not authenticated to an individual process. The popup may be obscured by some full-screen apps; real X11 testing is required.

## Spotify

`sudo -u adega-kiosk -H flatpak info com.spotify.Client` checks visibility from the kiosk account. If absent, install system-wide from Flathub:

```sh
sudo flatpak remote-add --system --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
sudo flatpak install --system flathub com.spotify.Client
```

Do not migrate the owner's profile or credentials. If still failing, after clicking Spotify, inspect `sudo -u adega-kiosk -H sh -c 'tail -n 50 "$HOME/.local/state/adega/launch.log"'`. The log is local; redact private information before sharing. Log may grow; rotate manually if needed. No automatic fallback to web player.

## Rollback

With no external app open, `sudo install -m 0644 /opt/adega-kiosk-pilot/launcher.py.v092.bak /opt/adega-kiosk-pilot/launcher.py` then Alt+F4 on launcher. The helper is unused by the restored launcher. The original owner launcher is untouched.

## Validation

17 unit tests: 11 window management tests and six existing session tests, including syntax. No GTK runtime installed here, so no actual window manager, Flatpak, Spotify or overlay test performed. This does not harden the session against escape and does not enable Android guest input. Keep remote services off in the pilot until migration is validated.
