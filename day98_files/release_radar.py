"""
day 98 - custom automation: K-pop New Release Radar

What it automates: checking Apple Music for new K-pop songs, then looking up each
one's key and BPM by hand before making music with it. This script does it for me:

  1. Reads my watchlist (watchlist.txt)
  2. Asks the iTunes API for each artist's songs released in the last 7 days
  3. Sends each new song to MY Producer's Toolkit API (Day 96, live on Render),
     which listens to the preview and estimates the key, BPM and chords
  4. Writes a report (reports/radar-YYYY-MM-DD.md) and emails me a digest

GitHub Actions runs it every Friday morning (.github/workflows/day98-release-radar.yml),
so it works even when my computer is off.

Run it yourself:
    python release_radar.py                 # last 7 days, emails if set up
    python release_radar.py --days 30       # look further back
    python release_radar.py --no-email      # just write the report

Email (optional) - set these in creds.env (local) or as GitHub secrets:
    EMAIL=where_the_digest_goes@example.com
  then EITHER
    RESEND_API_KEY=re_xxxxxxxx     (free from https://resend.com)
  OR
    EMAIL_PASSWORD=your_gmail_app_password
"""

import argparse
import html
import os
import smtplib
import sys
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

import requests
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / "creds.env")

TOOLKIT_API = os.environ.get("TOOLKIT_API", "https://kgreen-producer-toolkit.onrender.com").rstrip("/")
ITUNES_SEARCH = "https://itunes.apple.com/search"
ITUNES_LOOKUP = "https://itunes.apple.com/lookup"
ITUNES_PAUSE = 3.2        # seconds between iTunes calls (Apple allows about 20 per minute)
WAKE_TIMEOUT = 90         # Render's free plan sleeps; the first call can take ~60 s
ANALYZE_TIMEOUT = 120
MAX_SONGS = 15            # most songs to analyze in one run (keeps the email readable)


# ---------- reading the watchlist ----------

def read_watchlist(path):
    """Lines like "ATEEZ | 1439301205" -> [("ATEEZ", 1439301205), ...] (id may be None)."""
    artists = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, artist_id = (part.strip() for part in line.partition("|"))
        artists.append((name, int(artist_id) if artist_id.isdigit() else None))
    return artists


# ---------- iTunes ----------

last_itunes_call = 0.0


def itunes(url, params):
    """Call iTunes politely: wait between calls, retry once if it hiccups."""
    global last_itunes_call
    for attempt in range(2):
        wait = ITUNES_PAUSE - (time.monotonic() - last_itunes_call)
        if wait > 0:
            time.sleep(wait)
        last_itunes_call = time.monotonic()
        try:
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            return response.json().get("results", [])
        except (requests.RequestException, ValueError) as error:
            if attempt == 1:
                raise
            print(f"    iTunes hiccup ({error.__class__.__name__}), trying again...")
            time.sleep(10)


def find_artist_id(name):
    """No id in the watchlist? Use the iTunes artist whose name matches exactly."""
    results = itunes(ITUNES_SEARCH, {"term": name, "entity": "musicArtist", "limit": 5})
    exact = [a for a in results if a.get("artistName", "").lower() == name.lower()]
    best = (exact or results or [None])[0]
    return best["artistId"] if best else None


def new_songs(artist_id, since):
    """The artist's songs released on or after `since` that have a preview.

    The same song is often on a single AND an album, so keep one copy of each title
    (the earliest release).
    """
    results = itunes(ITUNES_LOOKUP, {"id": artist_id, "entity": "song", "limit": 50, "sort": "recent"})
    songs = {}
    for track in results:
        if track.get("wrapperType") != "track" or not track.get("previewUrl"):
            continue
        released = datetime.fromisoformat(track["releaseDate"].replace("Z", "+00:00"))
        if released < since or released > datetime.now(timezone.utc) + timedelta(days=1):
            continue                                   # too old, or a pre-release not out yet
        key = track["trackName"].strip().lower()
        if key not in songs or released < songs[key]["released"]:
            songs[key] = {
                "id": track["trackId"],
                "title": track["trackName"],
                "artist": track["artistName"],
                "album": track.get("collectionName", ""),
                "released": released,
                "apple_music": track.get("trackViewUrl", ""),
                "artwork": track.get("artworkUrl100", ""),
            }
    return sorted(songs.values(), key=lambda s: s["released"], reverse=True)


# ---------- my Producer's Toolkit API ----------

def wake_toolkit():
    """Render's free plan sleeps after 15 idle minutes, so poke it first."""
    for attempt in range(3):
        try:
            requests.get(f"{TOOLKIT_API}/api/delay/120", timeout=WAKE_TIMEOUT).raise_for_status()
            return True
        except requests.RequestException as error:
            print(f"  Toolkit API not awake yet ({error.__class__.__name__}), attempt {attempt + 1}/3")
            time.sleep(15)
    return False


def analyze(song):
    """Ask my API for key/BPM/chords. Returns (analysis, None) or (None, error text)."""
    try:
        response = requests.get(f"{TOOLKIT_API}/api/analyze", params={"id": song["id"]},
                                timeout=ANALYZE_TIMEOUT)
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        return None, f"couldn't reach the Toolkit API ({error.__class__.__name__})"
    if response.status_code != 200:
        return None, data.get("error", f"HTTP {response.status_code}")
    return data["analysis"], None


# ---------- the report ----------

def song_page(song):
    return f"{TOOLKIT_API}/song/{song['id']}"


def bpm_text(analysis):
    bpm = analysis.get("bpm") or "?"
    also = analysis.get("bpm_could_also_be") or []
    return f"{bpm} (or {' / '.join(map(str, also))})" if also else str(bpm)


def chord_text(analysis):
    pairs = zip(analysis.get("main_chords", []), analysis.get("numerals", []))
    return " · ".join(f"{chord} ({numeral})" for chord, numeral in pairs) or "?"


def markdown_report(results, days, checked):
    today = datetime.now().strftime("%B %d, %Y")
    lines = [f"# 🎧 New Release Radar - {today}", "",
             f"Checked {checked} artists for songs released in the last {days} days.", ""]
    if not results:
        lines.append("No new songs this time.")
    for song, analysis, error in results:
        lines.append(f"## {song['title']} - {song['artist']}")
        lines.append(f"*{song['album']}* · released {song['released']:%b %d, %Y}")
        lines.append("")
        if error:
            lines.append(f"Couldn't analyze it: {error}")
        else:
            lines += [f"- **Key:** {analysis['key']}",
                      f"- **BPM:** {bpm_text(analysis)}",
                      f"- **Main chords:** {chord_text(analysis)}",
                      f"- **Confidence:** {analysis['confidence']}"]
        lines += ["", f"[Full analysis]({song_page(song)}) · [Apple Music]({song['apple_music']})", ""]
    return "\n".join(lines)


def html_report(results, days, checked):
    """The email version. Colors are set on every element so dark-mode mail apps can't
    turn the text invisible (dark text on white, links at 6.9:1 contrast)."""
    e = html.escape
    cards = []
    for song, analysis, error in results:
        if error:
            details = f'<p style="margin:6px 0;color:#8a1116;">Couldn\'t analyze it: {e(error)}</p>'
        else:
            details = (
                f'<table style="border-collapse:collapse;margin:8px 0;color:#1f2328;">'
                f'<tr><td style="padding:2px 12px 2px 0;color:#55606b;">Key</td><td><b>{e(analysis["key"])}</b></td></tr>'
                f'<tr><td style="padding:2px 12px 2px 0;color:#55606b;">BPM</td><td><b>{e(bpm_text(analysis))}</b></td></tr>'
                f'<tr><td style="padding:2px 12px 2px 0;color:#55606b;">Chords</td><td><b>{e(chord_text(analysis))}</b></td></tr>'
                f'<tr><td style="padding:2px 12px 2px 0;color:#55606b;">Confidence</td><td>{e(analysis["confidence"])}</td></tr>'
                f'</table>')
        cards.append(
            f'<div style="border:1px solid #d5dde3;border-radius:10px;padding:14px;margin:0 0 14px;background:#ffffff;">'
            f'<img src="{e(song["artwork"])}" alt="" width="80" height="80" style="float:right;border-radius:6px;margin-left:10px;">'
            f'<h2 style="margin:0;font-size:18px;color:#050d18;">{e(song["title"])}</h2>'
            f'<p style="margin:2px 0;color:#1f2328;">{e(song["artist"])}</p>'
            f'<p style="margin:2px 0;color:#55606b;font-size:14px;">{e(song["album"])} · {song["released"]:%b %d, %Y}</p>'
            f'{details}'
            f'<p style="margin:6px 0 0;clear:both;"><a style="color:#0a5f8c;" href="{e(song_page(song))}">Full analysis</a>'
            f' · <a style="color:#0a5f8c;" href="{e(song["apple_music"])}">Apple Music</a></p></div>')
    body = "".join(cards) or '<p style="color:#1f2328;">No new songs this time.</p>'
    return (f'<div style="background:#f4fafd;padding:20px;font-family:Arial,sans-serif;color:#1f2328;">'
            f'<div style="max-width:620px;margin:0 auto;">'
            f'<h1 style="font-size:22px;color:#050d18;">🎧 New Release Radar</h1>'
            f'<p style="color:#1f2328;">Checked {checked} artists for songs released in the last {days} days.</p>'
            f'{body}'
            f'<p style="color:#55606b;font-size:13px;">Key, BPM and chords from my '
            f'<a style="color:#0a5f8c;" href="{TOOLKIT_API}">Producer\'s Toolkit API</a> (estimates from the 30-second preview).</p>'
            f'</div></div>')


# ---------- email (same Resend / Gmail approach as my Day 83 portfolio) ----------

def send_email(subject, html_body, text_body):
    to_addr = os.environ.get("EMAIL")
    if not to_addr:
        print("Email not set up (no EMAIL) - skipping the email.")
        return False
    if os.environ.get("RESEND_API_KEY"):
        response = requests.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}"},
            json={"from": os.environ.get("RESEND_FROM", "Release Radar <onboarding@resend.dev>"),
                  "to": [to_addr], "subject": subject, "html": html_body, "text": text_body},
            timeout=15)
        if not response.ok:
            print(f"Resend refused the email: {response.status_code} {response.text}")
            response.raise_for_status()
    elif os.environ.get("EMAIL_PASSWORD"):
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = subject, to_addr, to_addr
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as connection:
            connection.starttls()
            connection.login(user=to_addr, password=os.environ["EMAIL_PASSWORD"])
            connection.send_message(msg)
    else:
        print("Email not set up (no RESEND_API_KEY or EMAIL_PASSWORD) - skipping the email.")
        return False
    print(f"Emailed the digest.")
    return True


# ---------- main ----------

def main():
    parser = argparse.ArgumentParser(description="Find new releases and analyze them with my Producer's Toolkit API.")
    parser.add_argument("--days", type=int, default=7, help="how many days back to look (default 7)")
    parser.add_argument("--max-songs", type=int, default=MAX_SONGS, help=f"most songs to analyze (default {MAX_SONGS})")
    parser.add_argument("--no-email", action="store_true", help="only write the report file")
    parser.add_argument("--watchlist", default=HERE / "watchlist.txt", help="watchlist file")
    args = parser.parse_args()

    since = datetime.now(timezone.utc) - timedelta(days=args.days)
    artists = read_watchlist(args.watchlist)
    print(f"Checking {len(artists)} artists for releases since {since:%b %d, %Y}...")

    found, failed = [], 0
    for name, artist_id in artists:
        try:
            artist_id = artist_id or find_artist_id(name)
            if not artist_id:
                print(f"  {name}: not found on iTunes")
                continue
            songs = new_songs(artist_id, since)
        except (requests.RequestException, ValueError) as error:
            failed += 1
            print(f"  {name}: iTunes error ({error.__class__.__name__}), skipping")
            continue
        print(f"  {name}: {len(songs)} new")
        found += songs
    if failed == len(artists):
        sys.exit("iTunes didn't answer for any artist - try again later.")

    found.sort(key=lambda s: s["released"], reverse=True)
    if len(found) > args.max_songs:
        print(f"Found {len(found)} songs - analyzing the newest {args.max_songs}.")
        found = found[:args.max_songs]

    results = []
    if found:
        print(f"Waking my Producer's Toolkit API ({TOOLKIT_API})...")
        awake = wake_toolkit()
        for song in found:
            if awake:
                analysis, error = analyze(song)
            else:
                analysis, error = None, "the Toolkit API didn't wake up"
            summary = error or f"{analysis['key']}, {analysis['bpm']} BPM"
            print(f"  {song['title']} - {song['artist']}: {summary}")
            results.append((song, analysis, error))

    text = markdown_report(results, args.days, len(artists))
    reports = HERE / "reports"
    reports.mkdir(exist_ok=True)
    report_file = reports / f"radar-{datetime.now():%Y-%m-%d}.md"
    report_file.write_text(text, encoding="utf-8")
    # The same digest as the email, to open in a browser.
    page = html_report(results, args.days, len(artists))
    html_file = report_file.with_suffix(".html")
    html_file.write_text(f'<!doctype html><meta charset="utf-8"><title>New Release Radar</title>'
                         f'<body style="margin:0;background:#f4fafd;">{page}</body>', encoding="utf-8")
    print(f"Wrote {report_file.relative_to(HERE)} and {html_file.name}")

    if not args.no_email:
        count = len(results)
        subject = f"🎧 New Release Radar: {count} new song{'s' if count != 1 else ''}"
        send_email(subject, page, text)


if __name__ == "__main__":
    main()
