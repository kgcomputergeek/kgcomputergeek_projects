"""
day 96 - custom API based website: Producer's Toolkit

A Flask website built on Apple's free iTunes Search API, plus my own JSON API:
- search any song (artwork + 30-second preview from iTunes)
- "listen" to the preview and estimate its BPM, key and chords (analyzer.py),
  with full chord names like Cmaj7 or C/E from musicpy (chord_namer.py)
- music theory tools for producers: scales, chords in a key, delay times,
  transposing, and chord progressions by mood (theory.py)
- a K-pop corner
"""

import json
import os
import secrets
import threading
from collections import OrderedDict
from urllib.parse import urlencode, urlparse

import requests
from flask import Flask, abort, jsonify, render_template, request, url_for

import analyzer
import theory

ITUNES_SEARCH = "https://itunes.apple.com/search"
ITUNES_LOOKUP = "https://itunes.apple.com/lookup"
TIMEOUT = 10                      # seconds to wait for Apple
MAX_PREVIEW_BYTES = 5_000_000     # a 30-second preview is about 1 MB
MAX_RESULTS = 25
CACHE_SIZE = 200                  # remember this many song analyses
ANALYZE_AT_ONCE = 2               # Render's free plan is small: limit parallel analyses

KPOP_GROUPS = [
    "BTS", "BLACKPINK", "TWICE", "Stray Kids", "NewJeans", "SEVENTEEN", "aespa",
    "IVE", "LE SSERAFIM", "ATEEZ", "ENHYPEN", "TXT", "Red Velvet", "EXO",
    "(G)I-DLE", "ITZY", "NCT 127", "BIGBANG", "Girls' Generation", "SHINee",
]

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.json.sort_keys = False        # keep JSON keys in the order I wrote them

analysis_cache = OrderedDict()
cache_lock = threading.Lock()
analyze_slots = threading.Semaphore(ANALYZE_AT_ONCE)


class UpstreamError(Exception):
    """Apple's API didn't answer properly."""


# ---------- iTunes API ----------

def itunes_get(url, params):
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as error:
        raise UpstreamError(f"couldn't reach the iTunes API ({error.__class__.__name__})") from error


def simplify(track):
    """Keep only the iTunes fields the site uses, with bigger artwork."""
    art = track.get("artworkUrl100", "")
    return {
        "id": track.get("trackId"),
        "title": track.get("trackName"),
        "artist": track.get("artistName"),
        "album": track.get("collectionName"),
        "genre": track.get("primaryGenreName"),
        "released": (track.get("releaseDate") or "")[:4],
        "artwork": art.replace("100x100bb", "300x300bb"),
        "preview_url": track.get("previewUrl"),
        "itunes_url": track.get("trackViewUrl"),
    }


def search_songs(query, limit=12):
    query = (query or "").strip()
    if not query:
        return []
    if len(query) > 100:
        raise theory.TheoryError("search is too long; use 100 characters or fewer")
    data = itunes_get(ITUNES_SEARCH, {"term": query, "entity": "song", "media": "music",
                                      "limit": max(1, min(limit, MAX_RESULTS))})
    return [simplify(t) for t in data.get("results", []) if t.get("previewUrl")]


def lookup_song(track_id):
    data = itunes_get(ITUNES_LOOKUP, {"id": track_id, "entity": "song"})
    songs = [t for t in data.get("results", []) if t.get("wrapperType") == "track"]
    return simplify(songs[0]) if songs else None


def download_preview(url):
    """Download the preview audio, only from Apple's servers and only up to 5 MB."""
    host = urlparse(url or "").hostname or ""
    if not (urlparse(url).scheme == "https" and (host == "apple.com" or host.endswith(".apple.com"))):
        raise UpstreamError("that preview isn't hosted by Apple")
    try:
        with requests.get(url, timeout=TIMEOUT, stream=True) as response:
            response.raise_for_status()
            chunks, size = [], 0
            for chunk in response.iter_content(64 * 1024):
                size += len(chunk)
                if size > MAX_PREVIEW_BYTES:
                    raise UpstreamError("the preview file is unexpectedly large")
                chunks.append(chunk)
    except requests.RequestException as error:
        raise UpstreamError("couldn't download the preview") from error
    return b"".join(chunks)


def analyze_song(song):
    """Analyze a song's preview (cached, so the same song is only analyzed once)."""
    with cache_lock:
        if song["id"] in analysis_cache:
            analysis_cache.move_to_end(song["id"])
            return analysis_cache[song["id"]]
    with analyze_slots:
        result = analyzer.analyze_audio(download_preview(song["preview_url"]))
    # Extras from the toolkit: where each main chord sits in the key, and delay times at that BPM.
    root_index = theory.parse_note(result["key_root"])
    result["numerals"] = [theory.numeral_for(c, root_index, result["key_mode"]) or "borrowed"
                          for c in result["main_chords_simple"]]
    result["chords_in_key"] = theory.chords_in_key(result["key_root"], result["key_mode"])
    result["scale"] = theory.scale(result["key_root"], result["key_mode"])["notes"]
    result["delay"] = theory.delay_times(result["bpm"]) if result["bpm"] else None
    with cache_lock:
        analysis_cache[song["id"]] = result
        while len(analysis_cache) > CACHE_SIZE:
            analysis_cache.popitem(last=False)
    return result


def song_from_request():
    """Find the song for /api/analyze: ?id=<iTunes track id> or ?q=<search words>."""
    track_id = request.args.get("id", "").strip()
    if track_id:
        if not track_id.isdigit() or len(track_id) > 15:
            raise theory.TheoryError("id must be an iTunes track number, like 1440833098")
        return lookup_song(track_id)
    query = request.args.get("q", "")
    if not query.strip():
        raise theory.TheoryError("send ?q=song name (and artist) or ?id=iTunes track id")
    found = search_songs(query, limit=1)
    return found[0] if found else None


# ---------- JSON API ----------

@app.errorhandler(theory.TheoryError)
def bad_input(error):
    if request.path.startswith("/api/"):
        return jsonify(error=str(error)), 400
    return render_template("error.html", message=str(error)), 400


@app.errorhandler(UpstreamError)
def upstream_failed(error):
    if request.path.startswith("/api/"):
        return jsonify(error=str(error)), 502
    return render_template("error.html", message=str(error)), 502


@app.errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return jsonify(error="not found. See / for the list of endpoints"), 404
    return render_template("error.html", message="Page not found."), 404


@app.get("/api/search")
def api_search():
    limit = request.args.get("limit", "10")
    if not limit.isdigit():
        raise theory.TheoryError("limit must be a number")
    query = request.args.get("q", "")
    if not query.strip():
        raise theory.TheoryError("send ?q=words to search, like ?q=Dynamite BTS")
    results = search_songs(query, int(limit))
    return jsonify(query=query, count=len(results), results=results)


@app.get("/api/analyze")
def api_analyze():
    song = song_from_request()
    if not song:
        return jsonify(error="no song with a preview found"), 404
    try:
        analysis = analyze_song(song)
    except ValueError as error:          # silent / undecodable preview
        return jsonify(error=f"couldn't analyze this preview: {error}"), 422
    return jsonify(song=song, analysis=analysis)


@app.get("/api/scale/<root>")
@app.get("/api/scale/<root>/<name>")
def api_scale(root, name="major"):
    return jsonify(theory.scale(root, name))


@app.get("/api/key/<root>")
@app.get("/api/key/<root>/<mode>")
def api_key(root, mode="major"):
    return jsonify(theory.chords_in_key(root, mode))


@app.get("/api/chord/<symbol>")
def api_chord(symbol):
    return jsonify(theory.chord_notes(symbol))


@app.get("/api/delay/<int:bpm>")
def api_delay(bpm):
    return jsonify(theory.delay_times(bpm))


@app.get("/api/transpose")
def api_transpose():
    steps = request.args.get("steps", "0").strip()
    if not steps.lstrip("-").isdigit():
        raise theory.TheoryError("steps must be a whole number, like 3 or -2")
    return jsonify(theory.transpose(request.args.get("notes", ""), int(steps)))


@app.get("/api/progression")
def api_progression():
    return jsonify(theory.progression(request.args.get("key", "C"),
                                      request.args.get("mood", "happy")))


@app.get("/api/kpop")
def api_kpop():
    return jsonify(groups=KPOP_GROUPS,
                   try_it=url_for("api_search", q="NewJeans", _external=True))


@app.after_request
def json_as_web_page(response):
    """Add ?view=html to any /api/ link to see its JSON as a readable web page.

    Browsers show raw JSON with their own colors (on my Mac in Dark Mode the text was
    invisible until highlighted), so the website's links use this. Apps like Postman
    leave it off and get plain JSON.
    """
    if (request.path.startswith("/api/") and request.args.get("view") == "html"
            and response.is_json):
        pretty = json.dumps(response.get_json(), indent=2, ensure_ascii=False)
        raw_args = {k: v for k, v in request.args.items() if k != "view"}
        raw_url = request.path + ("?" + urlencode(raw_args) if raw_args else "")
        page = render_template("json_view.html", pretty=pretty, raw_url=raw_url,
                               status=response.status_code)
        return app.response_class(page, status=response.status_code, mimetype="text/html")
    return response


# ---------- Website ----------

ENDPOINTS = [
    ("/api/search?q=Dynamite BTS", "Search songs (iTunes): title, artist, artwork, preview"),
    ("/api/analyze?q=Let It Be Beatles", "Listen to a song's preview: BPM, key, chords"),
    ("/api/scale/C/minor", "Notes of a scale (major, minor, dorian, blues, pentatonic...)"),
    ("/api/key/A/minor", "The 7 chords in a key, with Roman numerals"),
    ("/api/chord/Am7", "Notes in a chord"),
    ("/api/delay/120", "Delay/reverb times in ms for each note length"),
    ("/api/transpose?notes=Am,F,C,G&steps=3", "Move notes or chords up or down"),
    ("/api/progression?key=G&mood=dreamy", "A chord progression for a mood"),
    ("/api/kpop", "K-pop groups to explore"),
]


@app.get("/")
def home():
    query = request.args.get("q", "").strip()
    results = search_songs(query) if query else []
    return render_template("home.html", query=query, results=results, endpoints=ENDPOINTS,
                           kpop=KPOP_GROUPS, moods=list(theory.PROGRESSIONS),
                           scales=list(theory.SCALES), notes=theory.NOTES)


@app.get("/song/<int:track_id>")
def song_page(track_id):
    song = lookup_song(track_id)
    if not song or not song["preview_url"]:
        abort(404)
    error = None
    try:
        analysis = analyze_song(song)
    except (ValueError, UpstreamError) as problem:
        analysis, error = None, str(problem)
    return render_template("song.html", song=song, analysis=analysis, error=error)


@app.get("/tools")
def tools():
    """The theory tools form: run whichever tool was submitted and show its result."""
    tool = request.args.get("tool", "")
    a = request.args
    runners = {
        "scale": lambda: theory.scale(a.get("root", "C"), a.get("scale", "major")),
        "key": lambda: theory.chords_in_key(a.get("root", "C"), a.get("mode", "major")),
        "delay": lambda: theory.delay_times(int(a.get("bpm", "120") or 0)
                                            if a.get("bpm", "120").isdigit() else 0),
        "transpose": lambda: theory.transpose(a.get("notes", ""), int(a.get("steps", "0"))
                                              if a.get("steps", "0").lstrip("-").isdigit() else 99),
        "progression": lambda: theory.progression(a.get("root", "C"), a.get("mood", "happy")),
    }
    if tool not in runners:
        abort(404)
    try:
        result, error = runners[tool](), None
    except theory.TheoryError as problem:
        result, error = None, str(problem)
    return render_template("tools.html", tool=tool, result=result, error=error, args=a,
                           moods=list(theory.PROGRESSIONS), scales=list(theory.SCALES),
                           notes=theory.NOTES)


if __name__ == "__main__":
    app.run(debug=True, port=5096)
