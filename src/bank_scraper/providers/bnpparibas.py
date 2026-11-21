import re
from decimal import Decimal

from bs4 import BeautifulSoup
from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class BnpParibasProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        response = requests.get("https://www.bnpparibas.pl/kursy-walut", timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "lxml")
        table = soup.select_one("table.rates_table")
        if table is None:
            raise ValueError("BNP Paribas exchange rate table not found")

        headers = [cell.get_text(strip=True) for cell in table.select("thead th")]
        currency_column = headers.index("Waluta")
        bank_buy_column = headers.index("Kupno")
        bank_sell_column = headers.index("Sprzedaż")

        rates: Rates = {}
        for row in table.select("tbody > tr"):
            cells = row.find_all("td", recursive=False)
            label = cells[currency_column].get_text(" ", strip=True)
            quote = re.fullmatch(r"([0-9]+)\s+([A-Z]{3})", label)
            if quote is None:
                raise ValueError(f"Invalid BNP Paribas currency quote: {label}")
            units, currency = quote.groups()
            quantity = int(units)
            if quantity <= 0 or currency in rates:
                raise ValueError(f"Invalid or duplicate BNP Paribas currency quote: {label}")

            buy = Decimal(cells[bank_sell_column].get_text(strip=True).replace(",", "."))
            sell = Decimal(cells[bank_buy_column].get_text(strip=True).replace(",", "."))
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid BNP Paribas buy/sell rates for {currency}")

            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        if not rates:
            raise ValueError("BNP Paribas exchange rate table is empty")

        return rates
