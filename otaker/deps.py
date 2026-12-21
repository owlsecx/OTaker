

#!/usr/bin/env python3
# ╔══════════════════════════════════════════════════════════════════╗
# ║   Tool      : Otaker — Subdomain Asset Visualizer               ║
# ║   Category  : ORecon / Visual Intelligence                      ║
# ║   Purpose   : Screenshots · HTML Report · ASN · Wayback · CVE  ║
# ║   Developer : khaled.s.haddad                                   ║
# ║   Website   : owlsec.org                                        ║
# ║   Version   : v1.0                                              ║
# ║   Year      : 2026                                              ║
# ╚══════════════════════════════════════════════════════════════════╝

from __future__ import annotations
import argparse

import os
import sys
import csv
import json
import time
import signal
import socket
import hashlib
import ipaddress
import warnings
import threading
import subprocess
import textwrap
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
