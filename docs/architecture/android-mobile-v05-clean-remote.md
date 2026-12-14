# ADEGA Mobile v0.5 — Clean Remote & Live Keyboard

Development update to Mobile v0.4. The running Core v0.5 linux-pilot and its database are unchanged. SDK 37 permission handling, USB/ADB reverse and SSH tunnel remain in place. No production networking changes.

## Design

The remote fills the available space with one gesture surface. A single tap clicks; two quick taps are delivered as separate clicks; hold still for at least 500 ms and release for right click; two-finger motion scrolls. A physical double click depends on X11 timing and network latency. Sensitivity, audio, directional controls and diagnostics are in Options. Home and Keyboard remain directly accessible.

The keyboard opens a native Android input dialog. It sends committed IME text automatically through keyboard.text; provisional composition is not transmitted. The local text is only a transcript of this editing session, not a copy of the active remote document. Suffix edits generate BackSpace and new text; Enter explicitly sends Return and clears the local transcript. Use a focused text editor for tests, not a shell. Never enter passwords. Unsupported control characters, emoji/surrogate pairs and text beyond 256 characters per editing session are rejected. Some IMEs commit an entire word rather than every key; actual X11 character support depends on keyboard layout. No clipboard access or remote screen streaming.

RemoteInputQueue serializes moves, scroll, clicks and committed text/key commands using the same single HTTP worker. Adjacent movement is coalesced and bounded; distinct clicks are retained. The bounded queue rejects overflow of discrete batches and may discard motion under congestion. Input is cleared on lease loss, backgrounding and remote-tab disposal. No automatic replay. An accepted local queue entry is not yet confirmation of execution; network errors are shown and control invalidated. Timing remains best effort REST with 25 ms minimum spacing, not WebSocket. Persistent button holds/drag are deferred.

## Verification

Run the pure Kotlin checks (domain sources plus tools/mobile-checks). Android compilation, gestures, IME integration and X11 text delivery must be validated on the physical phone. Test using Mousepad or another text editor: tap the editor, open Keyboard, type `ADEGA 123`, space, accented letters, Backspace, Enter; check text on the Acer and test right-click and double-tap. Check that release disables input. Do not send shell commands or passwords. If text fails, check focused window and backend logs; a successful dispatch is not a guarantee of application-level delivery.
