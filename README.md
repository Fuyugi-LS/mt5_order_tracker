<div align="center">

<img src="assets/icon.ico" alt="MT5 Order Tracker icon" width="128" height="128">

# MT5 Order Tracker

**Monitor a single MT5 trade and pause automatically near high-impact news**

[![Python](https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=flat-square&logo=windows&logoColor=white)]()
[![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)

> Connects to MetaTrader 5, watches a specific ticket by ID, and automatically pauses monitoring for 30 minutes when a high-impact ForexFactory news event is within 15 minutes.

</div>

---

## Features

- **Ticket-based tracking** — specify any open position by ticket ID, no assumptions about how many trades are open
- **ForexFactory news guard** — scrapes high-impact events for today and sleeps 30 minutes when one is approaching
- **Thailand time (UTC+7)** — all log timestamps are `YYYY-MM-DD HH:MM:SS+7`
- **Native error popups** — errors spawn a real separate OS process (own PID), not a thread or Qt child
- **PyQt6 GUI** — Config / Controls / Log layout; log clears on each restart

---

## Installation

```batch
git clone https://github.com/Fuyugi-LS/mt5_order_tracker.git
cd mt5_order_tracker

pip install -r requirements.txt
```

---

## Usage

```batch
python order_tracker.py
```

1. Set the **MT5 Terminal Path** (Browse or paste directly)
2. Enter the **Ticket ID** of the open position to watch
3. Enter your **SL** and **TP** values
4. Click **Start** — news is fetched immediately, then MT5 connection begins

---

## Project Structure

```text
mt5_order_tracker/
├── order_tracker.py   # Entry point — wires GUI, worker, and error popups
├── assets/
│   └── icon.ico       # Window / taskbar icon
├── src/
│   ├── gui.py         # Pure PyQt6 GUI layer (no business logic)
│   ├── worker.py      # QThread — MT5 polling + ForexFactory scraper
│   └── error_popup.py # Standalone error popup (real subprocess, own PID)
└── requirements.txt
```

---

## Dependencies

- `PyQt6` — GUI framework
- `MetaTrader5` — MT5 terminal bridge
- `cloudscraper` — ForexFactory HTTP fetch (Cloudflare bypass)
- `beautifulsoup4` — ForexFactory HTML parser

---

## License

[MIT](LICENSE)
