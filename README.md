# browser-history-recall

A Claude Code skill that finds pages you've seen in your browser but can't quite remember.

## The problem

You know the feeling: *"I saw a cool tool somewhere yesterday afternoon — was it a Hacker News thread? a tweet? a search result? — I didn't bookmark it, and I can't remember what it was called."* The built-in history search in browsers is fine when you remember a keyword — but most of the time you remember the *vibe*: a rough time, where you came from, what the page was about, what you did there.

This skill teaches a Claude Code agent to combine those fragments into SQL queries against your local browser history database. When you remember the source (whether that's HN, Reddit, a Discord link, a Google search, or a social feed) but not the destination, it walks the visit graph via `visits.from_visit` to reconstruct the exact "saw it somewhere → clicked → landed here" path.

Works on Chrome, Edge, Brave, Arc, Vivaldi, Opera, Chromium — anything Chromium-based shares the same SQLite history schema. Firefox and Safari use different schemas and aren't supported.

## Install

Copy this prompt into your Claude Code session:

> Install the skill from https://github.com/suenyiyang/browser-history-recall into `~/.claude/skills/browser-history-recall`.

The agent will run:

```bash
git clone https://github.com/suenyiyang/browser-history-recall ~/.claude/skills/browser-history-recall
```

Claude Code discovers the skill on the next prompt — no restart needed.

## Example prompts

- "I saw a product yesterday — something about agents finding GitHub repos. Check my browser history."
- "Find the page I clicked into from Hacker News last week — about Rust, I think."
- "Which sites did I land on yesterday from a Google search result?"
- "There was a dashboard I had open Friday morning, dark theme, lots of charts. Help me find it again."
- "I signed up for a SaaS tool sometime this week but forgot the name. Find it."
- "Show me everything I clicked from Reddit on Saturday afternoon."
- "What did I open after that long YouTube video I was watching last night?"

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
