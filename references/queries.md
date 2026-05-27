# Chrome History SQL Recipes

All queries assume the history DB has been copied to `/tmp/history.db`:

```bash
sqlite3 /tmp/history.db "<query>"
```

## Schema cheatsheet

- `urls(id, url, title, visit_count, typed_count, last_visit_time, hidden)`
- `visits(id, url, visit_time, from_visit, transition, ...)` — `url` references `urls.id`; `from_visit` references `visits.id` (the previous visit in the navigation chain)
- Timestamps are microseconds since 1601-01-01 UTC (Windows FILETIME). Convert:
  - To unix epoch: `last_visit_time/1000000 - 11644473600`
  - Pretty: `datetime(last_visit_time/1000000-11644473600, 'unixepoch', 'localtime')`

## Recipes

### Keyword search across URL and title

```sql
SELECT datetime(last_visit_time/1000000-11644473600, 'unixepoch', 'localtime') AS visit,
       url, title
FROM urls
WHERE (url LIKE '%KEYWORD%' OR title LIKE '%KEYWORD%')
  AND last_visit_time > 0
ORDER BY last_visit_time DESC
LIMIT 50;
```

For fuzzy topics, OR multiple keywords together — the user's memory is rarely the exact term:

```sql
WHERE (title LIKE '%agent%' OR title LIKE '%github%'
    OR url   LIKE '%repo%'  OR title LIKE '%coding%')
```

### Time-window scan

Absolute window:

```sql
SELECT datetime(last_visit_time/1000000-11644473600, 'unixepoch', 'localtime') AS visit,
       url, title
FROM urls
WHERE last_visit_time/1000000 - 11644473600
        BETWEEN strftime('%s', '2026-05-26 17:00:00')
        AND     strftime('%s', '2026-05-26 18:00:00')
ORDER BY last_visit_time;
```

Relative window:

```sql
WHERE last_visit_time/1000000 - 11644473600 > strftime('%s', 'now', '-1 day')
```

### Referrer-chain trace: "what did I click into FROM source X"

The most powerful move when the user remembers the source but not the destination.

```sql
SELECT datetime(v2.visit_time/1000000-11644473600, 'unixepoch', 'localtime') AS t,
       u2.url AS landed_on, u2.title,
       u1.url AS came_from
FROM visits v1
JOIN visits v2 ON v2.from_visit = v1.id
JOIN urls u1   ON v1.url = u1.id
JOIN urls u2   ON v2.url = u2.id
WHERE u1.url LIKE '%x.com%'   -- swap for twitter.com, news.ycombinator.com,
                              -- google.com/search, discord.com, slack.com, etc.
  AND v2.visit_time/1000000 - 11644473600 > strftime('%s', 'now', '-2 days')
ORDER BY v2.visit_time DESC
LIMIT 50;
```

Filter further by excluding the source itself (stop showing X-internal navigation):

```sql
  AND u2.url NOT LIKE '%x.com%'
  AND u2.url NOT LIKE '%t.co%'
```

### Reverse: "where did I come from when landing on URL Y"

Useful when the user remembers a fragment of the destination domain but not how they got there.

```sql
SELECT datetime(v.visit_time/1000000-11644473600, 'unixepoch', 'localtime') AS t,
       u.url, u.title,
       u_from.url AS came_from
FROM visits v
JOIN urls u ON v.url = u.id
LEFT JOIN visits v_from ON v.from_visit = v_from.id
LEFT JOIN urls u_from   ON v_from.url   = u_from.id
WHERE u.url LIKE '%SUSPECTED_DOMAIN%'
ORDER BY v.visit_time DESC
LIMIT 20;
```

### Walk the visit chain around a target

Once a candidate is found, see what came immediately before and after to confirm it's the right session:

```sql
SELECT v.id,
       datetime(v.visit_time/1000000-11644473600, 'unixepoch', 'localtime') AS t,
       u.url, u.title, v.from_visit
FROM visits v JOIN urls u ON v.url = u.id
WHERE v.visit_time BETWEEN <target_visit_time> - 600000000  -- 10 min before
                       AND <target_visit_time> + 600000000  -- 10 min after
ORDER BY v.visit_time;
```

Microseconds: 1 minute = 60_000_000.

### Most-visited pages (long-term landmarks)

```sql
SELECT visit_count, url, title
FROM urls
WHERE visit_count > 5
ORDER BY visit_count DESC
LIMIT 50;
```

### Title-less entries (often signups / redirects / SPA shells)

Signup pages and redirect hops are surprisingly useful landmarks — they often appear in the chain right next to the "real" page.

```sql
SELECT datetime(last_visit_time/1000000-11644473600, 'unixepoch', 'localtime'), url
FROM urls
WHERE (title IS NULL OR title = '') AND last_visit_time > 0
ORDER BY last_visit_time DESC
LIMIT 30;
```

### Distinct hosts visited in a window

Helps the user spot "oh yeah it was on that domain" without scrolling individual URLs:

```sql
SELECT substr(url, 1, instr(substr(url, 9), '/') + 8) AS host,
       COUNT(*) AS visits,
       MAX(last_visit_time) AS last_ts
FROM urls
WHERE last_visit_time/1000000 - 11644473600 > strftime('%s', 'now', '-1 day')
GROUP BY host
ORDER BY last_ts DESC
LIMIT 30;
```

### Filter by transition type

The `visits.transition` column encodes how the visit happened (link click, typed URL, bookmark, autocomplete, form submit, reload, ...). The low byte is the core type:

- `0` link click
- `1` typed in address bar
- `2` auto-bookmark
- `3` subframe (iframe, etc. — usually noise)
- `5` from address-bar autocomplete
- `6` from a start page
- `7` form submit
- `8` reload

To find pages the user *typed* (likely intentional destinations):

```sql
SELECT datetime(v.visit_time/1000000-11644473600, 'unixepoch', 'localtime'), u.url, u.title
FROM visits v JOIN urls u ON v.url = u.id
WHERE (v.transition & 0xFF) = 1
ORDER BY v.visit_time DESC
LIMIT 30;
```

To exclude iframe noise from referrer searches, add `AND (v2.transition & 0xFF) != 3`.
