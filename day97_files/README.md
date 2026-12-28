# Day 97 — An Online Shop: my Music Production Store 🎵

**Live site:** https://kgreen-music-store.onrender.com
(free Render plan: the first visit after a quiet spell takes 30–60 seconds to wake up)

The assignment: build an eCommerce website with Flask that has items for sale, a working
cart and checkout, real payments (Stripe), and login/registration.

I didn't start from scratch. I **cloned my Day 83 portfolio website** and added a store to it,
so the shop lives on my own site, next to my projects and reading list. I sell what I actually
make: **custom music production**.

| Product | Length | Price |
|---|---|---|
| Tone | 10–15 sec | $4 / tone |
| Theme Song | 45 sec – 1 min | $7 / track |
| Short Song | 1:30 – 2 min | $12 / track |
| Medium-Length Song | 2:30 – 3 min | $15 / track |

> **Test mode only.** Payments go through Stripe's *test mode*, so no real money moves.
> To try it, use card **4242 4242 4242 4242**, any future expiry date, and any 3-digit CVC.
> The app refuses to start checkout with a live Stripe key.

## What it does

| Page | What you can do |
|---|---|
| **Home** | My portfolio (from Day 83), now with a Music Production section |
| **Music Store** | See the 4 products, pick how many, add to cart |
| **Cart** | Change amounts, remove items, see the total, check out. The cart count shows in the sidebar |
| **Sign up / Log in** | Create an account or log in. You need one to check out |
| **Checkout** | Stripe's own payment page (Stripe Checkout), then back to my site |
| **My Orders** | Every paid order with its receipt. On each order you tell me what you want made (what it's for, vibe/genre, songs it should sound like, deadline) |
| About · Reading · Contact | Same as Day 83 |

## Screenshots

**1. Stripe's checkout page** (sandbox), with my cart's items and the server's prices:

![Stripe Checkout in sandbox mode: Short Song and 2 Theme Songs, $26.00](screenshots/stripe-checkout.jpg)

**2. Back on my site after paying.** The order is marked **Paid** and asks what I want made:

![Paid order page with receipt and the track details form](screenshots/paid-order.jpg)

**3. My Stripe dashboard in Sandbox / Test mode.** The site uses the `sk_test_` key (kept in `creds.env`, never committed):

![Stripe dashboard API keys page in sandbox mode, keys hidden](screenshots/stripe-sandbox-keys.jpg)

## How a purchase works

1. Add tracks to the cart. The cart is saved in your browser session, so it survives logging in.
2. Click **Check out**. If you're not logged in, you go to log in, then come back to your cart.
3. My server saves a **pending** order using **its own prices**, then asks Stripe for a checkout page
   with those items. (Prices never come from the browser, so nobody can edit the page to pay $0.01.)
4. You pay on Stripe's page. **Card numbers never touch my server.**
5. Stripe sends you back to `/checkout/success?session_id=...`. My server **asks Stripe directly**
   whether that session is paid *and* that the amount matches the order. Only then is the order marked paid
   and the cart emptied.
6. On the order page you describe your track(s). If email is set up, I get an email with the order and the brief.

There's also an optional **webhook** (`/stripe/webhook`). Stripe can tell the site about a payment directly,
so the order is marked paid even if you close the tab before coming back. It only turns on if
`STRIPE_WEBHOOK_SECRET` is set, and it checks Stripe's signature on every message.

## Security I added

| What | Why |
|---|---|
| Passwords hashed with Werkzeug (`generate_password_hash`) | The database never stores real passwords |
| Same "Wrong email or password" message either way | Nobody can test which emails have accounts |
| CSRF tokens on every form (Flask-WTF `CSRFProtect`) | Another website can't secretly submit my forms (like "add to cart" or "log out") |
| Log out is a form button, not a link | A link could be triggered by an image on another site |
| `?next=` links must stay on my site | Stops "open redirect" tricks after logging in |
| You can only see your own orders | Someone else's order number gives a 404 |
| Prices come from `products.py` on the server | The browser can't change what Stripe charges |
| Live Stripe keys are refused | This is a class project: test mode only |
| Secrets come from `creds.env` / Render settings | `creds.env` is in `.gitignore` and never committed |

## Project files

```
day97_files/portfolio-store/
├── main.py            # Day 83 portfolio + store, cart, accounts, checkout, orders
├── products.py        # the 4 products and prices (edit here)
├── requirements.txt
├── templates/
│   ├── header.html    # sidebar: added Music Store, Cart (with count), My Orders, Log in/out
│   ├── index.html     # added the Music Production section
│   ├── _page_title.html  # title bar + test-mode banner + messages for store pages
│   ├── store.html  cart.html  auth.html  orders.html  order.html  message.html
│   └── (about, reading, contact, footer from Day 83)
└── static/assets/css/store.css   # store styles (all colors pass WCAG AA)
```

## Run it locally

```bash
cd day97_files/portfolio-store
pip install -r requirements.txt
```

Create `creds.env` next to `main.py` (never commit it):

```
STRIPE_SECRET_KEY=sk_test_...
```

Get the key from the Stripe dashboard: switch on **Test mode**, then **Developers → API keys → Secret key**.
Then run `python main.py` and open http://127.0.0.1:5097

The Stripe account can use any email. It doesn't need to match the site's accounts, GitHub, or Render:
the site only needs the test secret key.

## Deploying on Render

It's the `kgreen-music-store` service in the repo's `render.yaml` (free plan, root folder `day97_files/portfolio-store`).
After the first deploy, open the service's **Environment** tab and set `STRIPE_SECRET_KEY` to the `sk_test_...` key.

Free-plan note: the database is a SQLite file, so accounts and orders reset when the service restarts or redeploys.
Stripe keeps its own record of every test payment in the dashboard.

## Issues I ran into (and how I fixed them)

| Issue | Fix |
|---|---|
| My real store sells one product and isn't a Flask app, so it couldn't meet the assignment by itself (it needs a cart, login and Flask) | Built the store into my Day 83 portfolio instead, with 4 products |
| Accidentally using a live Stripe key would charge real cards | `stripe_key()` only accepts `sk_test_` / `rk_test_` keys. Anything else turns checkout off and logs an error |
| Logged-out shoppers clicking **Check out** would land on a POST-only URL after logging in (405 error) | Checkout sends them to log in with `next=/cart`, and the cart is kept in the session |
| The template's light blue (`#149ddd`) is only 3:1 on white, below WCAG AA for text | Store buttons, prices and links use `#0a5f8c` (6.9:1). I checked every color pair with a contrast script |
| Links sent to Stripe have to be `https://` on Render, but Render talks to the app over plain http behind its proxy | Added Werkzeug's `ProxyFix` so Flask builds the right `https://` links |
| Trusting the `session_id` in the success URL alone would let someone fake a paid order | The server retrieves the session from Stripe and checks it's paid and the amount matches |
| When I ran `main.py` myself, I got "Address already in use" | A copy of the server was already running on port 5097. Only one program can use a port, so stop the other one first (or use the one that's running) |
| The order page said "Stripe also emails a receipt", but Stripe doesn't send receipt emails in test mode | Changed it to "Paid through Stripe as (email)" |
| My Stripe dashboard screenshot showed my account ID and another email in a Chrome pop-up | Cropped the screenshots to just the parts that matter before adding them |
| Two checks in my own test script failed: I expected `next=%2Fcart` but Flask writes `next=/cart`, and the page escapes "isn't" as `isn&#39;t` | The site was right. I fixed the tests and re-ran them |

## How I tested it

- **38-check test script** (Flask test client, with Stripe faked), covering:
  - Every page loads, and the cart math is right (including the 10-per-item limit).
  - A form posted without a CSRF token is blocked.
  - Sign-up rules: short password, mismatched passwords, duplicate email.
  - A wrong password is rejected, and an "evil" `next` link is ignored.
  - Checkout sends the server's prices to Stripe.
  - An unpaid or wrong-amount session stays pending, and a paid one is marked paid and empties the cart.
  - The order brief saves, and another user can't see your order or confirm your payment.
  - A live key is refused.
- **Real Stripe test-mode checkout**: 1 Short Song + 2 Theme Songs = $26.00, paid with card 4242 4242 4242 4242.
  The order came back marked Paid, and the cart emptied (see screenshots).

## Resources I used

- The Day 97 assignment PDF (example: [Wait But Why store](https://store.waitbutwhy.com/))
- [Stripe Checkout docs](https://stripe.com/docs/payments/checkout) and [Stripe test cards](https://docs.stripe.com/testing)
- [Flask-Login docs](https://flask-login.readthedocs.io/)
- [Flask-WTF CSRF protection](https://flask-wtf.readthedocs.io/en/stable/csrf/)
- [Werkzeug ProxyFix](https://werkzeug.palletsprojects.com/en/stable/middleware/proxy_fix/)
- My Day 83 portfolio, built on the [BootstrapMade iPortfolio template](https://bootstrapmade.com/iportfolio-bootstrap-portfolio-websites-template/)
