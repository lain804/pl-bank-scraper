import re
from decimal import Decimal

from bs4 import BeautifulSoup
from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class AliorProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        url = "https://www.aliorbank.pl/dodatkowe-informacje/informacje/kursy-walut.html"
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "lxml")
        table = soup.select_one("table.currencies-table")
        if table is None:
            raise ValueError("Alior Bank exchange rate table not found")

        headers = [
            [cell.get_text(strip=True) for cell in row.find_all("th", recursive=False)]
            for row in table.select("thead > tr")
        ]
        if (
            len(headers) != 2
            or headers[0][:4] != ["Kraj", "Waluta", "Symbol", "Dewizy"]
            or headers[1][:2] != ["Skup", "Sprzedaż"]
        ):
            raise ValueError("Alior Bank non-cash exchange rate columns not found")

        rates: Rates = {}
        for row in table.select("tbody > tr"):
            _, name, symbol, bank_buy, bank_sell = row.find_all("td", recursive=False)[:5]
            # Footnotes identify product-specific quotes that can duplicate a standard currency.
            if name.get_text(strip=True).endswith("*"):
                continue

            label = symbol.get_text(" ", strip=True)
            quote = re.fullmatch(r"([0-9]+)\s+([A-Z]{3})", label)
            if quote is None:
                raise ValueError(f"Invalid Alior Bank currency quote: {label}")
            units, currency = quote.groups()
            quantity = int(units)
            if quantity <= 0 or currency in rates:
                raise ValueError(f"Invalid or duplicate Alior Bank currency quote: {label}")

            buy = Decimal(bank_sell.get_text(strip=True).replace(",", "."))
            sell = Decimal(bank_buy.get_text(strip=True).replace(",", "."))
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid Alior Bank buy/sell rates for {currency}")

            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        if not rates:
            raise ValueError("Alior Bank exchange rate table has no standard rates")

        return rates
