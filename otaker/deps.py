from __future__ import annotations
import argparse
import atexit
import base64

import os
import sys
import csv
import fcntl
import html
import json
import time
import re
import select
import shutil
import signal
import socket
import hashlib
import ipaddress
import warnings
import threading
import tempfile
import textwrap
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
