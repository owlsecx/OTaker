

from __future__ import annotations
from .deps import requests, warnings

warnings.filterwarnings("ignore")
try:
    requests.packages.urllib3.disable_warnings()  # type: ignore
except Exception:
    pass

# ═══════════════════════════════════════════════════════════════════
#   CONSTANTS
# ═══════════════════════════════════════════════════════════════════

APP_NAME             = "Otaker"
VERSION              = "v1.0"
DEVELOPER            = "khaled.s.haddad"
WEBSITE              = "owlsec.org"

DEFAULT_WORKERS      = 4
HTTP_TIMEOUT         = 10
PAGE_LOAD_TIMEOUT    = 30
SCREEN_WAIT          = 2.5
SCROLL_WAIT          = 0.8
MAX_WORKERS_HARD     = 16
MAX_PAGE_HEIGHT      = 15000
MAX_PAGE_WIDTH       = 3840

CHROMIUM_PATHS = [
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/snap/bin/chromium",
]
CHROMEDRIVER_PATHS = [
    "/usr/bin/chromedriver",
    "/usr/local/bin/chromedriver",
    "/snap/bin/chromedriver",
]

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

# Output format choices
FORMAT_HTML  = "html"
FORMAT_JSON  = "json"
FORMAT_CSV   = "csv"
FORMAT_ALL   = "all"
