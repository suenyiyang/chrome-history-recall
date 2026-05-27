---
name: browser-history-recall
description: Find a page in the user's browser history when they can't remember the exact URL or keywords. Works with Chrome, Edge, Brave, Arc, Vivaldi, Opera, Chromium — any Chromium-derived browser. Trigger whenever the user is hunting for a half-remembered page — "that thing I saw about agents", "the dashboard I had open yesterday", "some repo I clicked into last week", "a tool I signed up for but forgot the name", "check my browsing history for the site I saw". Especially powerful when the user remembers the SOURCE they came from (a social feed, a Hacker News post, a Google search, a chat link) but not the destination — this skill traces referrer chains to reconstruct what they clicked into. Use generously, even when the user doesn't say the word "history" — any vague "where did I see X" question is in scope.
---

# Browser History Recall

The user can't remember a page they recently visited. Their memory is partial: maybe they know the source ("came from a Google search"), the topic ("about agents"), a rough time ("yesterday afternoon"), or a vague visual ("dark theme, lots of code"). The job is to combine those fragments into SQL queries against the local browser history database and surface plausible matches.

Works on **Chrome, Edge, Brave, Arc, Vivaldi, Opera, Chromium** — they all share the same SQLite schema (a `History` file with `urls` and `visits` tables). Firefox and Safari use different schemas and are out of scope; see `references/paths.md`.

## Workflow

### 1. Ask for fragments

Get whatever the user can remember before opening any database. The more axes, the tighter the search. Useful prompts:

- **When**: today / yesterday / this week / a specific day or time of day?
- **Source**: how did they find it — a social feed, a Hacker News post, a Google search, a Discord / Slack link, someone shared it?
- **Topic or category**: any noun helps — product name, person, tech, location.
- **Browser & profile**: Chrome Personal? Chrome Work? Arc? Brave? History is per-profile, so this matters.
- **What they did there**: signed up? bookmarked? closed quickly? opened in a new tab? Signup / login URLs are strong landmarks because their titles are often distinctive.
- **Visuals**: product homepage? long article? GitHub repo? social post? dashboard?

Don't grill them — one or two axes is usually enough. Get what they have and start searching.

### 2. Locate the history database

Run the helper to list every Chromium browser installed and every profile inside, *with display names* (the names the user actually sees, like "Personal", not just `Profile 1`):

```bash
python3 ~/.claude/skills/browser-history-recall/scripts/locate_profiles.py
```

Confirm the right profile with the user by name. If the script isn't available, see `references/paths.md` for the per-OS, per-browser path table.

### 3. Copy the history DB

The `History` file is locked while the browser is running. Always copy first; never query the original:

```bash
cp "<profile-path>/History" /tmp/history.db
```

If `cp` fails with "Resource busy" or the copy comes back empty, the browser has an exclusive lock — ask the user to quit it, or use SQLite's online backup:

```bash
sqlite3 "<profile-path>/History" ".backup /tmp/history.db"
```

If recent visits seem to be missing, also copy the WAL sidecar files (`History-journal`, `History-wal`, `History-shm`) into the same directory — they hold writes that haven't been folded into the main DB yet.

### 4. Query for recall

Browser timestamps are microseconds since 1601-01-01 UTC (Windows FILETIME). Convert with `last_visit_time/1000000 - 11644473600`. All ready-to-run SQL lives in `references/queries.md` — copy from there rather than reinventing.

Match the strategy to what the user remembers:

| User remembers... | Strategy |
|---|---|
| Topic keywords | LIKE search across `url` and `title` in `urls` |
| Rough time only | Sort by `last_visit_time` within a window |
| Source + destination unknown | **Referrer-chain trace** (see below) |
| Destination domain + time | Domain filter + time window |
| Visited multiple times | Sort by `visit_count` desc |
| Saw it but didn't click | Won't be in history — check open tabs / bookmarks instead |

#### The referrer trick

When the user says "I clicked into it from somewhere but don't remember where it took me", this is the move. The `visits` table has a `from_visit` column that links each visit to the visit that referred it — so you can ask "show me every page reached *from* domain X in the last two days":

```sql
SELECT datetime(v2.visit_time/1000000-11644473600, 'unixepoch', 'localtime') AS t,
       u2.url AS landed_on, u2.title,
       u1.url AS came_from
FROM visits v1
JOIN visits v2 ON v2.from_visit = v1.id
JOIN urls u1   ON v1.url = u1.id
JOIN urls u2   ON v2.url = u2.id
WHERE u1.url LIKE '%SOURCE_DOMAIN%'
  AND v2.visit_time/1000000 - 11644473600 > strftime('%s', 'now', '-2 days')
ORDER BY v2.visit_time DESC
LIMIT 50;
```

This reconstructs the exact "saw it on source → clicked → landed here" path. Substitute `SOURCE_DOMAIN` with whatever the user remembers (`news.ycombinator.com`, `google.com/search`, `reddit.com`, `discord.com`, `twitter.com`, `x.com`, `slack.com`, etc.).

### 5. Present candidates

Show 3-10 ranked candidates with: visit time, title, URL, and (when relevant) the referrer that led there. Group visually if there are obvious clusters (same domain, same session). Let the user pick.

If nothing fits, ask for *another* fragment rather than running ten more queries — "do you remember roughly what color the page was, or whether you signed up?" cuts the search faster than brute force.

## Things to keep in mind

- **Never query the original DB** — work from the `/tmp` copy. Querying the live file risks corruption.
- **Profile display name ≠ directory name.** "Personal" is `Profile 1` in `Local State`. The helper script maps these for you.
- **Incognito / private windows are never in history.** If the user used one, this skill can't help — say so plainly.
- **Sync history isn't local.** If the user signed in on a different device and synced, the page should still be findable, but `last_visit_time` may not match the user's memory of "when I saw it" on this machine.
- **Don't dump raw query output past ~50 rows.** Summarize or filter further.
- **Privacy.** Browsing history is sensitive. Only search for what the user asked about; don't browse around in unrelated data.
