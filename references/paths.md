# Chromium-Browser Profile Paths

Manual fallback when `scripts/locate_profiles.py` isn't available.

All paths below contain a `Local State` file (JSON, lists profile display names) at the top level and one folder per profile (`Default`, `Profile 1`, `Profile 2`, ...). The history file is `<profile>/History` (no extension — it's a SQLite DB).

## macOS

| Browser | Base path |
|---|---|
| Chrome | `~/Library/Application Support/Google/Chrome` |
| Chrome Beta | `~/Library/Application Support/Google/Chrome Beta` |
| Chrome Canary | `~/Library/Application Support/Google/Chrome Canary` |
| Edge | `~/Library/Application Support/Microsoft Edge` |
| Brave | `~/Library/Application Support/BraveSoftware/Brave-Browser` |
| Arc | `~/Library/Application Support/Arc/User Data` |
| Vivaldi | `~/Library/Application Support/Vivaldi` |
| Opera | `~/Library/Application Support/com.operasoftware.Opera` |
| Chromium | `~/Library/Application Support/Chromium` |

## Linux

| Browser | Base path |
|---|---|
| Chrome | `~/.config/google-chrome` |
| Chrome Beta | `~/.config/google-chrome-beta` |
| Edge | `~/.config/microsoft-edge` |
| Brave | `~/.config/BraveSoftware/Brave-Browser` |
| Vivaldi | `~/.config/vivaldi` |
| Opera | `~/.config/opera` |
| Chromium | `~/.config/chromium` |

Snap/Flatpak variants nest one extra level (e.g. `~/snap/chromium/common/chromium`).

## Windows

| Browser | Base path |
|---|---|
| Chrome | `%LOCALAPPDATA%\Google\Chrome\User Data` |
| Edge | `%LOCALAPPDATA%\Microsoft\Edge\User Data` |
| Brave | `%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data` |
| Arc | `%LOCALAPPDATA%\Packages\TheBrowserCompany.Arc_*\LocalCache\Local\Arc\User Data` |
| Vivaldi | `%LOCALAPPDATA%\Vivaldi\User Data` |
| Opera | `%APPDATA%\Opera Software\Opera Stable` |
| Chromium | `%LOCALAPPDATA%\Chromium\User Data` |

## Reading Local State to map display name → profile dir

```bash
python3 -c "
import json, sys
with open(sys.argv[1], encoding='utf-8') as f: d = json.load(f)
for k, v in d.get('profile', {}).get('info_cache', {}).items():
    print(f\"{k}: {v.get('name', '?')} | {v.get('user_name', '')}\")
" "<base>/Local State"
```

Example output:

```
Default: Work | alice@work.example
Profile 1: Personal | alice@personal.example
Profile 3: Testing | (no signed-in account)
```

The left column is the directory; pick by the human-readable name in the middle column.

## Non-Chromium browsers

This skill does **not** cover:

- **Firefox** — uses a different schema (Places, `places.sqlite`). The same general workflow applies (copy DB, query with SQL), but tables are `moz_places`, `moz_historyvisits`, `moz_bookmarks`. Profiles live under `~/Library/Application Support/Firefox/Profiles/` (macOS), `~/.mozilla/firefox/` (Linux), `%APPDATA%\Mozilla\Firefox\Profiles\` (Windows).
- **Safari** — history is in `~/Library/Safari/History.db` (macOS only). Schema is also different (`history_items`, `history_visits`).

If the user is on one of these, say so and offer to adapt the approach rather than searching the wrong DB.
