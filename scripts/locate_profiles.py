#!/usr/bin/env python3
"""Discover Chromium-derived browsers and their profiles on this machine.

Prints a table of every installed browser, every profile inside, and the
profile's display name (the one the user sees in the browser — like
"Personal" or "Work" — not just the directory name like "Profile 1").
"""

import glob
import json
import os
import platform
import sys
from pathlib import Path


def get_base_paths():
    system = platform.system()
    home = Path.home()

    if system == "Darwin":
        base = home / "Library" / "Application Support"
        return {
            "Chrome": [base / "Google" / "Chrome"],
            "Chrome Beta": [base / "Google" / "Chrome Beta"],
            "Chrome Canary": [base / "Google" / "Chrome Canary"],
            "Edge": [base / "Microsoft Edge"],
            "Brave": [base / "BraveSoftware" / "Brave-Browser"],
            "Arc": [base / "Arc" / "User Data"],
            "Vivaldi": [base / "Vivaldi"],
            "Opera": [base / "com.operasoftware.Opera"],
            "Chromium": [base / "Chromium"],
        }
    if system == "Linux":
        cfg = home / ".config"
        return {
            "Chrome": [cfg / "google-chrome"],
            "Chrome Beta": [cfg / "google-chrome-beta"],
            "Edge": [cfg / "microsoft-edge"],
            "Brave": [cfg / "BraveSoftware" / "Brave-Browser"],
            "Vivaldi": [cfg / "vivaldi"],
            "Opera": [cfg / "opera"],
            "Chromium": [cfg / "chromium"],
        }
    if system == "Windows":
        local = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
        roaming = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
        arc_glob = local / "Packages" / "TheBrowserCompany.Arc_*" / "LocalCache" / "Local" / "Arc" / "User Data"
        return {
            "Chrome": [local / "Google" / "Chrome" / "User Data"],
            "Edge": [local / "Microsoft" / "Edge" / "User Data"],
            "Brave": [local / "BraveSoftware" / "Brave-Browser" / "User Data"],
            "Arc": [Path(p) for p in glob.glob(str(arc_glob))],
            "Vivaldi": [local / "Vivaldi" / "User Data"],
            "Opera": [roaming / "Opera Software" / "Opera Stable"],
            "Chromium": [local / "Chromium" / "User Data"],
        }
    return {}


def list_profiles(browser_path):
    local_state = browser_path / "Local State"
    profiles = []

    # Profiles known to Local State (preferred — gives display names)
    known_dirs = set()
    if local_state.exists():
        try:
            with open(local_state, encoding="utf-8") as f:
                data = json.load(f)
            info_cache = data.get("profile", {}).get("info_cache", {})
            for dirname, info in info_cache.items():
                known_dirs.add(dirname)
                profile_dir = browser_path / dirname
                if not profile_dir.exists():
                    continue
                history = profile_dir / "History"
                profiles.append({
                    "dir": dirname,
                    "path": str(profile_dir),
                    "history": str(history) if history.exists() else None,
                    "name": info.get("name", dirname),
                    "gaia_name": info.get("gaia_name", ""),
                    "user_name": info.get("user_name", ""),
                })
        except (json.JSONDecodeError, OSError):
            pass

    # Fall back to directory scan for profiles missing from Local State
    if browser_path.exists():
        for entry in sorted(browser_path.iterdir()):
            if not entry.is_dir():
                continue
            if entry.name in known_dirs:
                continue
            if entry.name != "Default" and not entry.name.startswith("Profile "):
                continue
            history = entry / "History"
            profiles.append({
                "dir": entry.name,
                "path": str(entry),
                "history": str(history) if history.exists() else None,
                "name": entry.name,
                "gaia_name": "",
                "user_name": "",
            })

    return profiles


def main():
    print(f"OS: {platform.system()}  user: {os.environ.get('USER') or os.environ.get('USERNAME')}")
    print()
    any_found = False

    for browser, paths in get_base_paths().items():
        for path in paths:
            if not path.exists():
                continue
            profiles = list_profiles(path)
            if not profiles:
                continue
            any_found = True
            print(f"=== {browser} ===")
            print(f"Base: {path}")
            for p in profiles:
                tags = [t for t in (p["gaia_name"], p["user_name"]) if t]
                tags_s = f"  ({', '.join(tags)})" if tags else ""
                has_hist = "[HISTORY]" if p["history"] else "[no History file]"
                print(f"  {has_hist}  name={p['name']!r}  dir={p['dir']}{tags_s}")
                if p["history"]:
                    print(f"      cp \"{p['history']}\" /tmp/history.db")
            print()

    if not any_found:
        print("No Chromium-derived browsers found on this machine.")
        sys.exit(1)


if __name__ == "__main__":
    main()
