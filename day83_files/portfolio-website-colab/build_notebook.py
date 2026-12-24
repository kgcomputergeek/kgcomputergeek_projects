"""
Builds a self-contained Google Colab notebook (Day83_Portfolio_Website.ipynb)
that recreates the Day 83 portfolio website (templates/ + static/ folders),
pulls vendor libraries from CDNs, embeds the 3 referenced images inline, and
serves the Flask app through Colab's built-in port proxy.

Run with any Python 3:  python3 build_notebook.py
"""
import base64
import json
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "portfolio-website"
OUT = Path(__file__).resolve().parent / "Day83_Portfolio_Website.ipynb"


def read(rel):
    return (SRC / rel).read_text(encoding="utf-8")


def b64(rel):
    return base64.b64encode((SRC / rel).read_bytes()).decode("ascii")


# ---------------------------------------------------------------------------
# Colab-adapted main.py: identical app, but runnable from the notebook.
# ---------------------------------------------------------------------------
MAIN_PY = read("main.py")

# ---------------------------------------------------------------------------
# Colab header/footer load vendor libs from CDNs (no local static/vendor/).
# Everything else (main.css, main.js, images) is served locally.
# ---------------------------------------------------------------------------
HEADER_HTML = r"""<!DOCTYPE html>
<html lang="en">

<head>
  <meta charset="utf-8">
  <meta content="width=device-width, initial-scale=1.0" name="viewport">
  <title>Kym'Bria Green - Portfolio</title>
  <meta content="Portfolio of Kym'Bria Green, Software Engineer, Founder of KGCOMPUTERGEEK, LLC, and avid reader." name="description">
  <meta content="Kym'Bria Green, KGCOMPUTERGEEK, software engineer, portfolio, avid reader, books" name="keywords">

  <!-- Favicons -->
  <link href="{{ url_for('static', filename='assets/img/favicon.png') }}" rel="icon">
  <link href="{{ url_for('static', filename='assets/img/apple-touch-icon.png') }}" rel="apple-touch-icon">

  <!-- Fonts -->
  <link href="https://fonts.googleapis.com" rel="preconnect">
  <link href="https://fonts.gstatic.com" rel="preconnect" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Roboto:ital,wght@0,100;0,300;0,400;0,500;0,700;0,900;1,100;1,300;1,400;1,500;1,700;1,900&family=Poppins:ital,wght@0,100;0,200;0,300;0,400;0,500;0,600;0,700;0,800;0,900;1,100;1,200;1,300;1,400;1,500;1,600;1,700;1,800;1,900&family=Raleway:ital,wght@0,100;0,200;0,300;0,400;0,500;0,600;0,700;0,800;0,900;1,100;1,200;1,300;1,400;1,500;1,600;1,700;1,800;1,900&display=swap" rel="stylesheet">

  <!-- Vendor CSS (CDN) -->
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
  <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
  <link href="https://cdn.jsdelivr.net/npm/aos@2.3.4/dist/aos.css" rel="stylesheet">
  <link href="https://cdn.jsdelivr.net/npm/glightbox@3.3.0/dist/css/glightbox.min.css" rel="stylesheet">
  <link href="https://cdn.jsdelivr.net/npm/swiper@11/swiper-bundle.min.css" rel="stylesheet">

  <!-- Main CSS File -->
  <link href="{{ url_for('static', filename='assets/css/main.css') }}" rel="stylesheet">
</head>

<body class="{{ body_class | default('starter-page-page') }}">

  <header id="header" class="header dark-background d-flex flex-column">
    <i class="header-toggle d-xl-none bi bi-list"></i>

    <div class="profile-img">
      <img src="{{ url_for('static', filename='assets/img/headshot_glistening.jpg') }}" alt="Kym'Bria Green" class="img-fluid rounded-circle" style="width: 120px; height: 120px; object-fit: cover;">
    </div>

    <a href="{{ url_for('home') }}" class="logo d-flex align-items-center justify-content-center">
      <h1 class="sitename">Kym'Bria Green</h1>
    </a>

    <div class="social-links text-center">
      <a href="https://www.kgcomputergeek.com/" target="_blank" rel="noopener noreferrer" class="website" title="Website"><i class="bi bi-globe"></i></a>
      <a href="http://www.linkedin.com/in/kym-bria-green" target="_blank" rel="noopener noreferrer" class="linkedin" title="LinkedIn"><i class="bi bi-linkedin"></i></a>
      <a href="mailto:kgcomputergeek@gmail.com" class="email" title="Email"><i class="bi bi-envelope"></i></a>
    </div>

    <nav id="navmenu" class="navmenu">
      <ul>
        <li>
          <a href="{{ url_for('home') }}" class="{% if request.endpoint == 'home' %}active{% endif %}">
            <i class="bi bi-house navicon"></i> Home
          </a>
        </li>
        <li>
          <a href="{{ url_for('about') }}" class="{% if request.endpoint == 'about' %}active{% endif %}">
            <i class="bi bi-person navicon"></i> About
          </a>
        </li>
        <li>
          <a href="{{ url_for('reading') }}" class="{% if request.endpoint == 'reading' %}active{% endif %}">
            <i class="bi bi-book navicon"></i> Reading
          </a>
        </li>
        <li>
          <a href="{{ url_for('contact') }}" class="{% if request.endpoint == 'contact' %}active{% endif %}">
            <i class="bi bi-envelope navicon"></i> Contact
          </a>
        </li>
      </ul>
    </nav>

  </header>
"""

FOOTER_HTML = r"""  <footer id="footer" class="footer position-relative light-background">

    <div class="container">
      <div class="copyright text-center">
        <p>&copy; <span>Copyright 2026</span> <strong class="px-1 sitename">KAG @ KGCOMPUTERGEEK</strong> <span>All Rights Reserved</span></p>
      </div>
      <div class="credits">
        Designed by <a href="https://bootstrapmade.com/">BootstrapMade</a> | <a href="https://bootstrapmade.com/tools/">DevTools</a>
      </div>
    </div>

  </footer>

  <!-- Scroll Top -->
  <a href="#" id="scroll-top" class="scroll-top d-flex align-items-center justify-content-center"><i class="bi bi-arrow-up-short"></i></a>

  <!-- Preloader -->
  <div id="preloader"></div>

  <!-- Vendor JS (CDN) -->
  <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/aos@2.3.4/dist/aos.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/typed.js@2.1.0/dist/typed.umd.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/@srexi/purecounterjs@1.5.0/dist/purecounter_vanilla.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/waypoints@4.0.1/lib/noframework.waypoints.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/glightbox@3.3.0/dist/js/glightbox.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/imagesloaded@5.0.0/imagesloaded.pkgd.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/isotope-layout@3.0.6/dist/isotope.pkgd.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/swiper@11/swiper-bundle.min.js"></script>

  <!-- Main JS File -->
  <script src="{{ url_for('static', filename='assets/js/main.js') }}"></script>

</body>

</html>
"""

INDEX_HTML = read("templates/index.html")
ABOUT_HTML = read("templates/about.html")
READING_HTML = read("templates/reading.html")
CONTACT_HTML = read("templates/contact.html")
MAIN_CSS = read("static/assets/css/main.css")
MAIN_JS = read("static/assets/js/main.js")

IMAGES = {
    "static/assets/img/headshot_glistening.jpg": b64("static/assets/img/headshot_glistening.jpg"),
    "static/assets/img/favicon.png": b64("static/assets/img/favicon.png"),
    "static/assets/img/apple-touch-icon.png": b64("static/assets/img/apple-touch-icon.png"),
}


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": text}


def writefile(path, content):
    # %%writefile writes the literal cell body to `path`.
    return code(f"%%writefile {path}\n{content}")


cells = []

cells.append(md(
    "# Day 83 \u2014 Portfolio Website (Google Colab edition)\n"
    "\n"
    "**Kym'Bria Green** \u2014 Software Engineer, Founder of KGCOMPUTERGEEK, LLC, and avid reader.\n"
    "\n"
    "This notebook is **self-contained**. Just click **Runtime \u2192 Run all** and the last\n"
    "cell will open your portfolio in a new browser tab.\n"
    "\n"
    "It will automatically:\n"
    "1. Install Flask.\n"
    "2. Create the project folders (`templates/`, `static/assets/css`, `static/assets/js`, `static/assets/img`).\n"
    "3. Write `main.py`, all the HTML templates, `main.css`, and `main.js`.\n"
    "4. Decode the 3 embedded images into `static/assets/img/`.\n"
    "5. Start the Flask server and open it through Colab's port proxy.\n"
    "\n"
    "Vendor libraries (Bootstrap, Bootstrap Icons, AOS, Typed.js, Isotope, GLightbox, Swiper)\n"
    "are loaded from CDNs, so there is no bulky `static/assets/vendor/` folder to upload.\n"
))

cells.append(md("## 1. Install dependencies"))
cells.append(code("!pip install -q flask python-dotenv"))

cells.append(md("## 2. Create the project folder structure"))
cells.append(code(
    "import os\n"
    "\n"
    "for folder in [\n"
    "    'templates',\n"
    "    'static/assets/css',\n"
    "    'static/assets/js',\n"
    "    'static/assets/img',\n"
    "]:\n"
    "    os.makedirs(folder, exist_ok=True)\n"
    "\n"
    "print('Folders ready:')\n"
    "!find templates static -type d"
))

cells.append(md("## 3. Write `main.py` (the Flask app + your projects & books)\n"
                "\nEdit the `PROJECTS` and `BOOK_CATEGORIES` lists here to update your site."))
cells.append(writefile("main.py", MAIN_PY))

cells.append(md("## 4. Write the HTML templates"))
cells.append(writefile("templates/header.html", HEADER_HTML))
cells.append(writefile("templates/footer.html", FOOTER_HTML))
cells.append(writefile("templates/index.html", INDEX_HTML))
cells.append(writefile("templates/about.html", ABOUT_HTML))
cells.append(writefile("templates/reading.html", READING_HTML))
cells.append(writefile("templates/contact.html", CONTACT_HTML))

cells.append(md("## 5. Write the stylesheet and JavaScript"))
cells.append(writefile("static/assets/css/main.css", MAIN_CSS))
cells.append(writefile("static/assets/js/main.js", MAIN_JS))

cells.append(md("## 6. Decode the embedded images"))
image_lines = ["import base64", "", "IMAGES = {"]
for path, data in IMAGES.items():
    image_lines.append(f"    {path!r}: {data!r},")
image_lines.append("}")
image_lines.append("")
image_lines.append("for path, data in IMAGES.items():")
image_lines.append("    with open(path, 'wb') as f:")
image_lines.append("        f.write(base64.b64decode(data))")
image_lines.append("")
image_lines.append("print('Images written:')")
image_lines.append("!ls -la static/assets/img")
cells.append(code("\n".join(image_lines)))

cells.append(md(
    "## 7. Launch the website\n"
    "\n"
    "This starts Flask in the background and opens it in a new tab via Colab's port proxy.\n"
    "If the new tab is blocked, run the *iframe* cell below instead to view it inline.\n"
))
cells.append(code(
    "import threading, time\n"
    "from main import app\n"
    "\n"
    "PORT = 5001\n"
    "\n"
    "def _run():\n"
    "    app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False)\n"
    "\n"
    "threading.Thread(target=_run, daemon=True).start()\n"
    "time.sleep(2)\n"
    "print(f'Flask is running on port {PORT}')\n"
    "\n"
    "from google.colab.output import serve_kernel_port_as_window\n"
    "serve_kernel_port_as_window(PORT)"
))

cells.append(md("### (Optional) View inline instead of a new tab"))
cells.append(code(
    "from google.colab.output import serve_kernel_port_as_iframe\n"
    "serve_kernel_port_as_iframe(PORT, height='800')"
))

cells.append(md(
    "---\n"
    "### Notes\n"
    "- The **Contact** form tries to send an email via Gmail SMTP. That needs an\n"
    "  `EMAIL` / `EMAIL_PASSWORD` set as environment variables (or a `creds.env` file).\n"
    "  Without them the other pages work fine \u2014 only submitting the contact form errors.\n"
    "- To add books or projects later, edit the lists near the top of the **main.py** cell\n"
    "  (section 3) and re-run that cell plus the launch cell.\n"
))

notebook = {
    "cells": cells,
    "metadata": {
        "colab": {"provenance": [], "toc_visible": True},
        "kernelspec": {"display_name": "Python 3", "name": "python3"},
        "language_info": {"name": "python"},
    },
    "nbformat": 4,
    "nbformat_minor": 0,
}

OUT.write_text(json.dumps(notebook, indent=1), encoding="utf-8")
print(f"Wrote {OUT}  ({OUT.stat().st_size/1024:.0f} KB, {len(cells)} cells)")
