<h1 align="center">🦉 OTaker</h1>

<p align="center"><b>Subdomain Asset Visualizer</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Category-ORecon-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/OwlSec-Toolkit-0a0a0a?style=flat-square&labelColor=b30000" alt="OwlSec Toolkit"/>
  <img src="https://img.shields.io/badge/Version-2.0.0-0a0a0a?style=flat-square&labelColor=b30000"/>
</p>

<p align="center">
  <a href="https://github.com/owlsecx/OTaker/releases/tag/v2.0.0"><b>⬇️ Download v2.0.0</b></a> ·
  <a href="https://owlsec.org"><b>owlsec.org</b></a>
</p>

---

> ⚠️ **AUTHORISED USE ONLY** — Use only on systems you own or have explicit written permission to test. Unauthorised use is illegal.

## 📌 Overview

OTaker is a subdomain asset visualizer that turns a list of hosts into a visual intelligence report with screenshots, HTML output, ASN data and Wayback history. It drives a headless Chromium to capture full-page screenshots and enriches each asset with network and historical context. It runs with a bounded worker pool for authorized reconnaissance.

---

## ✨ Features

- Headless-Chromium full-page screenshots of discovered subdomains/assets
- Consolidated HTML report with visual asset cards
- ASN and network of every host (RIPEstat), Wayback Machine history
- Technology, CMS and WAF recognised by the traces they leave
- Comparison of two scans: new, gone and changed hosts, and pages that look different, side by side
- Bounded worker pool (default 4, hard cap 16) with HTTP and page-load timeouts
- CSV/JSON output and an offline --self-test

---

## ⚙️ Requirements

- **Linux**
- **Python 3.8+**, `requests` and `Pillow`
- For screenshots: Chromium or Google Chrome; no driver program is needed

## 📥 Install

```bash
git clone https://github.com/owlsecx/OTaker.git
cd OTaker
pip install .          # installs the `OTaker` command
# or run it without installing:
python3 -m otaker
```

## 🚀 Usage

```bash
OTaker                       # interactive menu
OTaker subdomains.txt 4 html ./out
OTaker subdomains.txt -o friday --baseline monday   # exit code 3 when something changed
OTaker --compare monday friday -o changes
OTaker subdomains.txt --no-screenshots
OTaker --self-test           # offline self-test
OTaker --help

# without installing:
python3 -m otaker --help
```

## 🗂️ Project layout

A Python package (`otaker/`): `banner`, `compare`, `constants`, `deps`, `driver`, `entry_point`, `export`, `help`, `htmlkit`, `menu`, `modules`, `output_select`, `report_html`, `scan`, `stats`, `ui`, `ui_helpers`, `utils`, `worker`.

---

## 🤝 Feedback and security

Report suspected vulnerabilities privately to **team@owlsec.org**. See the [security policy](https://github.com/owlsecx/owl-os/blob/main/SECURITY.md).

For non-security bugs and suggestions, [open an issue](https://github.com/owlsecx/OTaker/issues). Pull requests are welcome.

---

## 📦 Part of OwlSec Toolkit

This tool is part of the [OwlSec collection](https://github.com/owlsecx/owl-os#tools) of 313 open-source tools. [Owl OS 1.0 Security Core](https://owlsec.org) includes 275+ original tools and 100+ industry-standard tools.

🔗 [owlsec.org](https://owlsec.org)

---

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC

Released under the [GNU General Public License v3.0 only](LICENSE) (SPDX: `GPL-3.0-only`).
