# Day 98 — Custom Automation: K-pop New Release Radar 🎧

The assignment: automate some part of your life with Python.

**What I automated:** checking for new K-pop releases and working out each song's key, BPM and
chords before I make music with it. Every Friday morning a robot does it for me and emails me a digest.

It's built on **my own API from Day 96**, the [Producer's Toolkit](../day96_files/)
(live at https://kgreen-producer-toolkit.onrender.com), so this project is a real "customer" of an API I made.

![The weekly digest: new songs with key, BPM and chords](screenshots/radar-digest.png)

## How it works

```
watchlist.txt ──► iTunes API ──────────► new songs from the last 7 days
                  (what's new?)                │
                                               ▼
                  my Producer's Toolkit API ◄──┘   /api/analyze?id=<song>
                  (key, BPM, chords)               (listens to the 30-second preview)
                                               │
                                               ▼
              reports/radar-DATE.md + .html  and  an email digest
                                               ▲
              GitHub Actions runs it every Friday 8 AM Central (my Mac can be off)
```

1. **Reads my watchlist** ([`watchlist.txt`](watchlist.txt)): 14 K-pop groups, plus my own artist page so my own releases show up too.
2. **Asks iTunes** for each artist's newest songs and keeps the ones released in the last 7 days.
   - The same song is often on a single *and* an album, so it keeps one copy of each title.
   - Pre-release songs with a future date are skipped.
3. **Wakes my Toolkit API** (Render's free plan sleeps after 15 minutes, so the first call can take a minute),
   then sends each new song to `/api/analyze`.
4. **Writes a report** to `reports/` as Markdown and as a web page, and **emails me** the same digest.

## The schedule (GitHub Actions)

[`.github/workflows/day98-release-radar.yml`](../.github/workflows/day98-release-radar.yml) runs the radar
**every Friday at 14:00 UTC (8 AM Central)** on GitHub's computers. It also has a **Run workflow** button on the
repo's **Actions** tab to run it any time. Each run's report can be downloaded from the run's page.

Email settings are GitHub **secrets**, never in the code: repo **Settings → Secrets and variables → Actions**:

| Secret | What |
|---|---|
| `EMAIL` | Where the digest goes |
| `RESEND_API_KEY` | A free [Resend](https://resend.com) key (until you verify a domain, Resend only sends to the email you signed up with) |
| or `EMAIL_PASSWORD` | A Gmail app password instead of Resend |

Without them it still runs and saves the report; it just skips the email.

## Run it yourself

```bash
cd day98_files
pip install -r requirements.txt
python release_radar.py                  # last 7 days, emails if set up
python release_radar.py --days 30        # look further back
python release_radar.py --no-email       # just write the report
python release_radar.py --max-songs 5    # analyze fewer songs
```

For email on your own computer, make a `creds.env` next to the script (it's in `.gitignore`):
```
EMAIL=you@example.com
RESEND_API_KEY=re_...
```

Example output ([`reports/radar-2026-12-27.md`](reports/radar-2026-12-27.md)):
```
Checking 15 artists for releases since Dec 14, 2026...
  Stray Kids: 4 new
  aespa: 1 new
  ...
Waking my Producer's Toolkit API (https://kgreen-producer-toolkit.onrender.com)...
  Drama - aespa: A minor, 131 BPM
  PARTY'S NOT OVER - Stray Kids: Gb major, 112 BPM
  Christmas Love (Korean Version) - Stray Kids: G major, 84 BPM
Wrote reports/radar-2026-12-27.md and radar-2026-12-27.html
```

The key/BPM/chords are **estimates** from a 30-second preview (see the Day 96 README for how accurate they are),
so the digest shows the half/double-time BPM and a confidence level, and links to the full analysis.

## Issues I ran into (and how I fixed them)

| Issue | Fix |
|---|---|
| Many artists share a name on iTunes: two "ATEEZ"s, three "IVE"s, and "Itzy" the R&B artist | The watchlist pins each artist's iTunes id (`ATEEZ \| 1439301205`). Without an id it picks the exact name match |
| (G)I-DLE wasn't found under that name | iTunes lists them as **i-dle** now, so that's the name in the watchlist |
| The same song came back 2–5 times (single + album + versions on different releases) | Keep one copy per title, using the earliest release date |
| My Day 96 API only returns the release *year*, but the radar needs exact dates | Find new songs with iTunes directly (full dates), then use my API for the music analysis |
| iTunes allows about 20 calls a minute, and 15 artists = 15+ calls | Waits 3.2 seconds between iTunes calls and retries once on a hiccup |
| My API on Render's free plan sleeps, so the first call can time out | "Wake up" call first with a 90-second timeout and 3 tries, before analyzing |
| Chords ran together in the email ("Amadd9 (i)  F (VI)") because HTML squashes spaces | Separate chords with " · " |
| Dark-mode email apps can turn text invisible | Every element in the email sets its own text and background colors (WCAG AA) |

## How I tested it

- Ran it for real against iTunes and my live Toolkit API (last 14 days): 15 artists checked, 5 new songs, all 5 analyzed, about 80 seconds.
- Ran it without email set up: it writes the reports and says it's skipping the email (no crash).
- Opened the HTML digest in Chrome to check the layout and colors (screenshot above).

## Resources I used

- The Day 98 assignment PDF
- [iTunes Search API](https://performance-partners.apple.com/search-api) (`search` and `lookup`, `sort=recent`)
- My [Day 96 Producer's Toolkit API](../day96_files/)
- [GitHub Actions: scheduled workflows](https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule) and [using secrets](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions)
- [Resend email API](https://resend.com/docs/api-reference/emails/send-email) (same approach as my Day 83 contact form)
