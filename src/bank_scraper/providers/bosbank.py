import re
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from scrapling.fetchers import StealthyFetcher

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class BosBankProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        today = datetime.now(ZoneInfo("Europe/Warsaw")).date()
        for days_back in range(8):
            lookup_date = today - timedelta(days=days_back)
            page = StealthyFetcher.fetch(
                f"https://www.bosbank.pl/kursy-walut/{lookup_date.isoformat()}",
                solve_cloudflare=True,
            )
            if page.status == 404:
                continue
            if not 200 <= page.status < 300:
                raise RuntimeError(f"BOŚ Bank request for {lookup_date} failed with HTTP {page.status}")
            rates = BosBankProvider._parse_rates(page.html_content)
            if rates:
                return rates

        raise ValueError("No BOŚ Bank cash exchange rates for today or the previous 7 days")

    @staticmethod
    def _parse_rates(html: str) -> Rates:
        soup = BeautifulSoup(html, "lxml")
        table = soup.select_one("table")
        if table is None:
            if soup.select_one(".exchange-rates__empty:not(.exchange-rates__hide)"):
                return {}
            raise ValueError("BOŚ Bank exchange rate table not found")

        headers = [
            [cell.get_text(strip=True) for cell in row.find_all("th", recursive=False)]
            for row in table.select(":scope > thead > tr")
        ]
        if headers != [
            ["Kraj", "Waluta", "Ilość", "Dewizy", "Pieniądze", "Kurs średni NBP"],
            ["Kupno", "Sprzedaż", "Spread", "Kupno", "Sprzedaż"],
        ]:
            raise ValueError("Unexpected BOŚ Bank exchange rate columns")

        rates: Rates = {}
        for row in table.select(":scope > tbody > tr"):
            cells = [cell.get_text(strip=True) for cell in row.find_all("td", recursive=False)]
            if len(cells) != 10:
                raise ValueError("Unexpected BOŚ Bank exchange rate row")
            _, _, currency, units, _, _, _, bank_buy, bank_sell, _ = cells
            if re.fullmatch(r"[A-Z]{3}", currency) is None or currency in rates:
                raise ValueError(f"Invalid or duplicate BOŚ Bank currency: {currency}")
            if re.fullmatch(r"[1-9][0-9]*", units) is None:
                raise ValueError(f"Invalid BOŚ Bank quote quantity for {currency}")

            buy = Decimal(bank_sell.replace(",", "."))
            sell = Decimal(bank_buy.replace(",", "."))
            if buy == sell == 0:
                continue
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid BOŚ Bank cash buy/sell rates for {currency}")

            quantity = int(units)
            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        return rates
