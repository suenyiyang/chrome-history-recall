# chrome-history-recall

A Claude Code skill that finds pages you've seen in Chrome but can't quite remember.

## The problem

You know the feeling: *"I saw a cool tool on X yesterday afternoon, but I didn't bookmark it, and I can't remember what it was called."* Chrome's built-in history search is fine when you remember a keyword — but most of the time you remember the *vibe*: the source ("saw it on Twitter"), a rough time ("Tuesday-ish"), what the page was about ("something with agents and GitHub repos"), or what you did there ("I signed up").

This skill teaches a Claude Code agent to combine those fragments into SQL queries against Chrome's local history database. Its standout move is **referrer-chain tracing** — when you remember the source but not the destination, it walks Chrome's visit graph to reconstruct the exact "saw it on X → clicked → landed here" path.

Works on Chrome, Edge, Brave, Arc, Vivaldi, Opera, Chromium — anything Chromium-based shares the same SQLite schema.

## Install

Copy this prompt into your Claude Code session:

> Install the skill from https://github.com/suenyiyang/chrome-history-recall into `~/.claude/skills/chrome-history-recall`.

The agent will run:

```bash
git clone https://github.com/suenyiyang/chrome-history-recall ~/.claude/skills/chrome-history-recall
```

Claude Code discovers the skill on the next prompt — no restart needed.

## Example prompts

- "I saw a product on X yesterday — something about agents finding GitHub repos. Check my Chrome history."
- "There was a dashboard I had open Friday morning, dark theme, lots of charts. Help me find it again."
- "Find the page I clicked into from Hacker News last week — about Rust, I think."
- "Which sites did I land on yesterday from a Google search?"
- "I signed up for a SaaS tool sometime this week but forgot the name. Find it."
- "Show me everything I clicked from Twitter on Saturday afternoon."

## How it works

1. Asks for any fragments you remember — time, source, topic, what you did
2. Locates your Chromium browser profiles (by display name like "Personal", not just `Profile 1`)
3. Copies the locked `History` SQLite DB to `/tmp` — never queries the live file
4. Runs targeted SQL — keyword search, time-window scan, or referrer-chain trace
5. Returns ranked candidates with timestamps, titles, and (when relevant) the page that referred you in

## What it can't find

- Incognito / private windows — never written to history
- Firefox — different schema (Places, `places.sqlite`)
- Safari — different schema (`History.db`)

## License

MIT
