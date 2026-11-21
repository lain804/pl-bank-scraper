import re
from decimal import Decimal

from bs4 import BeautifulSoup
from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class DnbProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        response = requests.get("https://www.dnb.pl/pl/kursy-walut", timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "lxml")
        table = next(
            (
                caption.parent
                for caption in soup.select("table.kurs-tabela > caption")
                if caption.get_text(" ", strip=True) == "Transakcje gotówkowe"
            ),
            None,
        )
        if table is None:
            raise ValueError("DNB cash exchange rate table not found")

        rows = table.select("tr")
        if len(rows) < 2:
            raise ValueError("DNB cash exchange rate table is empty")
        headers = [cell.get_text(strip=True) for cell in rows[0].find_all("th", recursive=False)]
        currency_column = headers.index("Kod waluty")
        bank_buy_column = headers.index("Kupno")
        bank_sell_column = headers.index("Sprzedaż")

        rates: Rates = {}
        for row in rows[1:]:
            cells = row.find_all("td", recursive=False)
            currency = cells[currency_column].get_text(strip=True)
            if not re.fullmatch(r"[A-Z]{3}", currency) or currency in rates:
                raise ValueError(f"Invalid or duplicate DNB currency: {currency}")

            buy = Decimal(cells[bank_sell_column].get_text(strip=True))
            sell = Decimal(cells[bank_buy_column].get_text(strip=True))
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid DNB cash buy/sell rates for {currency}")

            rates[currency] = ExchangeRate(buy=buy, sell=sell)

        return rates
