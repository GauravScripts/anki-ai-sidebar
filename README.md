# Ask AI Sidebar for Anki

**Chat with ChatGPT, Gemini, Claude or Copilot in a sidebar, without leaving your Anki review.**

Click **Ask AI** next to *Sync* and a chat panel opens beside your card, the same way Gemini lives in Chrome's side panel or Copilot in Edge. Log in once with your normal account. No API keys, no billing setup.

![Ask AI sidebar next to an Anki card](docs/screenshots/sidebar.png)

## Features

- **Sidebar inside Anki**: opens next to the card you are reviewing and closes with one click (or `Ctrl+Shift+A`).
- **Normal login, no API keys**: you sign in on the AI site as you would in a browser. The login is remembered between sessions.
- **Choose any AI**: ChatGPT, Gemini, Claude and Copilot are built in. Add your own by entering any URL in the settings.
- **Send card**: pastes the current card (question, and answer if it is showing) into the chat box with a prompt such as "Explain this Anki flashcard:".
- **Fast**: the browser starts the first time you open the sidebar and then stays in memory, so reopening is instant.
- **Remembers your setup**: selected AI, sidebar width, shortcut and prompt are saved.

## Why does it use Edge or Chrome?

Anki 2.1.49 bundles a very old browser engine (Chromium 77). ChatGPT, Gemini and Google sign-in refuse to work in it. This add-on instead places a real **Microsoft Edge** (or **Google Chrome**) window exactly over the sidebar, clipped to just the page, so you get a modern browser with working logins, passkeys and Google sign-in.

## Requirements

- Windows 10 or 11
- Anki **2.1.49** (the version it was built and tested on)
- Microsoft Edge (already included with Windows) or Google Chrome

## Install

**From a release**

1. Download `ask_ai_sidebar.ankiaddon` from the [Releases](../../releases) page.
2. In Anki, open **Tools → Add-ons → Install from file…** and pick the downloaded file. You can also double-click it.
3. Restart Anki.

**From source**

1. Open **Tools → Add-ons → View Files** to find your `addons21` folder.
2. Copy this repository's contents into a new folder there, for example `addons21\ask_ai_sidebar`.
3. Restart Anki.

## Usage

1. Click **Ask AI** in the top bar, or press `Ctrl+Shift+A`.
2. The first time, give it a few seconds to start, then sign in to the AI you want.
3. Pick another AI from the drop-down at the top of the sidebar whenever you like.
4. While reviewing, press **Send card** to paste the current card into the chat, then press Enter on the site.
5. Close the sidebar with **✕**. Reopening it is instant.

| Button | What it does |
| --- | --- |
| ◀ ▶ | Back / forward |
| ⟳ | Reload |
| ⌂ | Restart this AI at its home page |
| Send card | Paste the current card into the chat box |
| ⚙ | Open settings |
| ✕ | Close the sidebar |

## Settings

Click **⚙** in the sidebar, or use **Tools → Add-ons → Ask AI Sidebar → Config**.

- **AI sites**: add, edit or remove entries (name and URL).
- **Browser**: Edge / Chrome (recommended) or Anki's built-in engine (old; most AI sites reject it).
- **Toggle shortcut** and the **prompt** placed before the card text.
- **Clear login data**: signs you out of every site (applied on the next Anki start).

Advanced options such as `browser_path` (to use a specific `msedge.exe` or `chrome.exe`) are in [`config.md`](config.md).

## Privacy

- The add-on has no server, analytics or telemetry. It never sends anything anywhere by itself.
- Logins and cookies are stored on your computer in the add-on's `user_files\browser` folder, in a profile separate from your everyday browser.
- Whatever you type or paste into an AI site, including cards sent with **Send card**, goes to that provider, as it would in any browser. Follow their terms and privacy policy.

## Limitations

- Windows only. It relies on Windows window APIs to place the browser over the sidebar.
- Built and tested on Anki 2.1.49 only.
- The sidebar lives in the main window, so it is available from the deck list and reviewer, not from the separate Browse window.
- The shortcut does not work while your keyboard focus is inside the chat page. Use the **✕** button or click back into Anki first.

## Troubleshooting

- **"Starting browser…" never goes away**: make sure Edge or Chrome is installed, or set `browser_path` in the add-on config.
- **Sidebar shows an old, broken page**: switch the **Browser** setting to Edge / Chrome and restart Anki.
- **I want to sign out**: Settings → **Clear login data**, then restart Anki.

## Build a release

```powershell
.\build.ps1
```

This creates `dist\ask_ai_sidebar.ankiaddon`, ready to attach to a GitHub release.

## Contributing

Issues and pull requests are welcome, especially bug reports with your Windows, Anki and Edge versions.

## License

[MIT](LICENSE)

*Not affiliated with Anki, OpenAI, Google, Anthropic or Microsoft. All product names belong to their owners.*
