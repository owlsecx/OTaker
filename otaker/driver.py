

from __future__ import annotations
from .deps import os, sys
from .constants import CHROMEDRIVER_PATHS, CHROMIUM_PATHS, PAGE_LOAD_TIMEOUT, UA
from .ui_helpers import err, nfo

# ═══════════════════════════════════════════════════════════════════
#   SELENIUM DRIVER
# ═══════════════════════════════════════════════════════════════════

def get_driver():
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service

    options = Options()
    for arg in [
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--log-level=3",
        "--window-size=1920,1080",
        "--ignore-certificate-errors",
        "--disable-extensions",
        "--disable-web-security",
        "--allow-running-insecure-content",
        "--disable-notifications",
        "--mute-audio",
        f"--user-agent={UA}",
    ]:
        options.add_argument(arg)

    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    binary = None
    for cb in CHROMIUM_PATHS:
        if os.path.exists(cb):
            binary = cb
            break
    if not binary:
        err("Chromium / Chrome not found.")
        nfo("Install: sudo apt install chromium chromium-driver")
        sys.exit(1)
    options.binary_location = binary

    cd = None
    for cpath in CHROMEDRIVER_PATHS:
        if os.path.exists(cpath):
            cd = cpath
            break
    if not cd:
        err("chromedriver not found.")
        nfo("Install: sudo apt install chromium-driver")
        sys.exit(1)

    service = Service(cd)
    driver  = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    return driver
