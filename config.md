Ask AI Sidebar adds an **Ask AI** button next to *Sync* that opens an AI chat site in a sidebar inside Anki.

You can edit all of this from the sidebar's gear button, or from this add-on's *Config* button.

- `providers`: list of `{"name": ..., "url": ...}` entries shown in the sidebar's drop-down.
- `current`: name of the provider that was last used.
- `engine`: `"browser"` (default) shows a real Microsoft Edge / Google Chrome window inside the sidebar, which is needed to sign in to ChatGPT, Gemini and similar sites. `"builtin"` uses Anki's own old browser engine, which most AI sites reject. Changing it needs an Anki restart.
- `browser_path`: optional full path to `msedge.exe` or `chrome.exe`; leave empty to auto-detect.
- `width`: sidebar width in pixels (remembered automatically).
- `shortcut`: keyboard shortcut that toggles the sidebar.
- `card_prompt`: text placed before the card when you press **Send card**.

Logins are stored in `user_files/browser` inside the add-on folder, so they survive restarts and add-on updates.
