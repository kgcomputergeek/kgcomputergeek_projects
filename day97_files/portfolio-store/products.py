"""The music production store's catalog.

Prices are in cents (400 = $4.00) because money in floats gets rounding errors,
and Stripe wants cents anyway. The server always uses THESE prices at checkout,
so nobody can change a price by editing the page in their browser.

To change a product, edit it here. The "slug" (the key) is used in links and the
cart, so keep it short with no spaces.
"""

PRODUCTS = {
    "tone": {
        "name": "Tone",
        "length": "10–15 sec",
        "price_cents": 400,
        "icon": "bi-bell",
        "description": "A short custom sound: ringtone, notification, intro sting or logo sound.",
    },
    "theme-song": {
        "name": "Theme Song",
        "length": "45 sec – 1 min",
        "price_cents": 700,
        "icon": "bi-music-note-beamed",
        "description": "A theme for your channel, podcast, stream, app or game.",
    },
    "short-song": {
        "name": "Short Song",
        "length": "1:30 – 2 min",
        "price_cents": 1200,
        "icon": "bi-vinyl",
        "description": "A short complete track with an intro, a main section and an ending.",
    },
    "medium-song": {
        "name": "Medium-Length Song",
        "length": "2:30 – 3 min",
        "price_cents": 1500,
        "icon": "bi-music-note-list",
        "description": "A full-length track with a complete song structure.",
    },
}

MAX_QUANTITY = 10   # most of one product per order (each track is custom work)


def money(cents):
    """400 -> "$4.00" """
    return f"${cents / 100:,.2f}"
