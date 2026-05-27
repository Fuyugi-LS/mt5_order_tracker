"""
QThread that polls MT5 and scrapes ForexFactory news.
"""

import datetime
import time

import cloudscraper
from bs4 import BeautifulSoup

try:
    import MetaTrader5 as mt5
except ImportError:
    mt5 = None  # type: ignore[assignment]

from PyQt6.QtCore import QThread, pyqtSignal

_TZ_TH = datetime.timezone(datetime.timedelta(hours=7))

_FF_BASE = "https://www.forexfactory.com/calendar"
_POLL_INTERVAL_SEC = 5 * 60
_NEWS_SLEEP_SEC = 30 * 60
_NEWS_TRIGGER_MIN = 15

_FF_HEADERS = {
    "Accept-Language": "en-US,en;q=0.9",
}


class MonitorWorker(QThread):
    log_message = pyqtSignal(str)
    status_changed = pyqtSignal(str)
    error = pyqtSignal(str)
    finished_ok = pyqtSignal()

    def __init__(self, mt5_path: str, ticket: int, sl: float, tp: float) -> None:
        super().__init__()
        self.mt5_path = mt5_path
        self.ticket = ticket
        self.sl = sl
        self.tp = tp
        self._running = True

    def stop(self) -> None:
        self._running = False

    def _log(self, msg: str) -> None:
        ts = datetime.datetime.now(_TZ_TH).strftime("%Y-%m-%d %H:%M:%S+7")
        self.log_message.emit(f"[{ts}] {msg}")

    def run(self) -> None:
        self._log("Fetching ForexFactory news...")
        news_events = self._fetch_ff_news() or []
        self._log(f"News fetched: {len(news_events)} high-impact event(s) today.")
        for event_dt, title in news_events:
            self._log(f"  {event_dt.strftime('%H:%M+7')}  {title}")

        if mt5 is None:
            self.error.emit("MetaTrader5 package is not installed.")
            return

        if not mt5.initialize(path=self.mt5_path):
            self.error.emit(f"MT5 initialize failed: {mt5.last_error()}")
            return

        try:
            self._monitor(news_events)
        finally:
            mt5.shutdown()
            if self._running:
                self.status_changed.emit("Stopped")

    def _monitor(self, news_events: list[tuple[datetime.datetime, str]]) -> None:
        self._log("Connected to MT5.")
        self._log(f"Monitoring ticket {self.ticket}  SL={self.sl}  TP={self.tp}")
        self.status_changed.emit("Running")

        position = self._get_position()
        if position is None:
            self.error.emit(f"Ticket {self.ticket} not found in open positions.")
            return

        last_fetch = datetime.datetime.now()

        while self._running:
            self._sleep(1)
            if not self._running:
                break

            now = datetime.datetime.now()

            if (now - last_fetch).total_seconds() >= _POLL_INTERVAL_SEC:
                fresh = self._fetch_ff_news()
                if fresh is None:
                    self._log("[WARN] FF refresh failed — using cached events.")
                else:
                    news_events = fresh
                last_fetch = now

            hit, event_title = self._upcoming_news(now, news_events)
            if hit:
                self._log(f"{event_title!r} news in range — pausing 30 minutes.")
                self.status_changed.emit("News pause")
                self._sleep(_NEWS_SLEEP_SEC)
                self.status_changed.emit("Running")
                continue

            position = self._get_position()
            if position is None:
                self._log(f"Ticket {self.ticket} is now closed.")
                self.status_changed.emit("Closed")
                self.finished_ok.emit()
                return

            triggered, reason = self._sl_tp_hit(position)
            if triggered:
                self._log(f"{reason} hit — sending market close.")
                if self._close_position(position):
                    self._log(f"Ticket {self.ticket} closed successfully.")
                    self.status_changed.emit("Closed")
                    self.finished_ok.emit()
                else:
                    self.error.emit(f"Market close failed: {mt5.last_error()}")
                return

    def _sleep(self, seconds: int) -> None:
        """Sleep in 1-second ticks so stop() is responsive."""
        for _ in range(seconds):
            if not self._running:
                return
            time.sleep(1)

    def _get_position(self):
        positions = mt5.positions_get()
        if positions is None:
            self._log(f"[WARN] positions_get failed: {mt5.last_error()}")
            return None
        for p in positions:
            if p.ticket == self.ticket:
                return p
        return None

    def _sl_tp_hit(self, position) -> tuple[bool, str]:
        tick = mt5.symbol_info_tick(position.symbol)
        if tick is None:
            self._log(f"[WARN] symbol_info_tick failed: {mt5.last_error()}")
            return False, ""
        if position.type == mt5.POSITION_TYPE_BUY:
            price = tick.bid
            if price <= self.sl:
                return True, "SL"
            if price >= self.tp:
                return True, "TP"
        else:
            price = tick.ask
            if price >= self.sl:
                return True, "SL"
            if price <= self.tp:
                return True, "TP"
        return False, ""

    def _close_position(self, position) -> bool:
        tick = mt5.symbol_info_tick(position.symbol)
        if tick is None:
            return False
        if position.type == mt5.POSITION_TYPE_BUY:
            order_type = mt5.ORDER_TYPE_SELL
            price = tick.bid
        else:
            order_type = mt5.ORDER_TYPE_BUY
            price = tick.ask
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": position.symbol,
            "volume": position.volume,
            "type": order_type,
            "position": position.ticket,
            "price": price,
            "deviation": 20,
            "magic": 0,
            "comment": "sl/tp",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        return result is not None and result.retcode == mt5.TRADE_RETCODE_DONE

    def _fetch_ff_news(self) -> list[tuple[datetime.datetime, str]] | None:
        today = datetime.date.today()
        week_param = today.strftime("%b%d.%Y").lower()  # e.g. "may27.2026"
        url = f"{_FF_BASE}?week={week_param}"

        try:
            scraper = cloudscraper.create_scraper()
            resp = scraper.get(url, headers=_FF_HEADERS, timeout=15)
            resp.raise_for_status()
        except Exception as exc:
            self._log(f"[WARN] ForexFactory unreachable: {exc}")
            return None

        if "calendar__row" not in resp.text:
            self._log("[WARN] ForexFactory returned non-calendar page (Cloudflare?) — using cached events.")
            return None

        try:
            soup = BeautifulSoup(resp.text, "html.parser")
            events: list[tuple[datetime.datetime, str]] = []
            current_date: datetime.date | None = None
            current_hour: datetime.datetime | None = None

            for row in soup.select("tr.calendar__row"):
                date_cell = row.select_one("td.calendar__date")
                if date_cell:
                    raw_date = date_cell.get_text(separator=" ", strip=True)
                    for fmt in ("%a %b %d", "%b %d"):
                        try:
                            parsed = datetime.datetime.strptime(raw_date, fmt)
                            current_date = parsed.replace(year=today.year).date()
                            current_hour = None
                            break
                        except ValueError:
                            continue
                    continue

                if current_date != today:
                    continue

                time_cell = row.select_one("td.calendar__time")
                if time_cell and time_cell.text.strip():
                    raw = time_cell.text.strip().lower()
                    if "day" in raw or "tent" in raw:
                        current_hour = None
                    else:
                        try:
                            t = datetime.datetime.strptime(raw, "%I:%M%p")
                            current_hour = t.replace(
                                year=current_date.year,
                                month=current_date.month,
                                day=current_date.day,
                            )
                        except ValueError:
                            current_hour = None

                title_cell = row.select_one(
                    "td.calendar__event span.calendar__event-title"
                )
                impact_cell = row.select_one("td.calendar__impact span")

                if not title_cell:
                    continue

                impact_class = (
                    " ".join(impact_cell.get("class", [])) if impact_cell else ""
                )
                impact_title = (
                    (impact_cell.get("title", "") or "").lower() if impact_cell else ""
                )
                if "red" not in impact_class and "high" not in impact_title:
                    continue

                if current_hour is None:
                    continue

                events.append((current_hour, title_cell.text.strip()))

            return events

        except Exception as exc:
            self._log(f"[WARN] FF parse error: {exc}")
            return None

    def _upcoming_news(
        self,
        now: datetime.datetime,
        events: list[tuple[datetime.datetime, str]],
    ) -> tuple[bool, str]:
        cutoff = now + datetime.timedelta(minutes=_NEWS_TRIGGER_MIN)
        for event_dt, title in events:
            if now <= event_dt <= cutoff:
                return True, title
        return False, ""
