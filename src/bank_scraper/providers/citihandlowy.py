import json
import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from bs4 import BeautifulSoup, Tag
from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class CitiHandlowyProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        url = "https://www.citihandlowy.pl/strefa-klienta/rynki-i-finanse/kursy-walut.html"
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        table = soup.select_one("table.grid-data__table")
        if table is None:
            raise ValueError("Citi Handlowy exchange rate table not found")

        headers = [cell.get_text(strip=True) for cell in table.select("thead th")]
        currency_column = headers.index("Waluta")
        bank_buy_column = headers.index("Pieniądze kupno")
        bank_sell_column = headers.index("Pieniądze sprzedaż")

        snapshots: defaultdict[datetime, list[Tag]] = defaultdict(list)
        for row in table.select("tbody > tr[data-filter-values]"):
            filters = json.loads(row["data-filter-values"])
            timestamp = datetime.strptime(f"{filters['Data']} {filters['Godzina']}", "%Y-%m-%d %H:%M:%S")
            snapshots[timestamp].append(row)
        if not snapshots:
            raise ValueError("No Citi Handlowy exchange rates")

        rates: Rates = {}
        for row in snapshots[max(snapshots)]:
            cells = [cell.get_text(strip=True) for cell in row.find_all("td", recursive=False)]
            if len(cells) != len(headers):
                raise ValueError("Unexpected Citi Handlowy exchange rate row")

            bank_buy = cells[bank_buy_column]
            bank_sell = cells[bank_sell_column]
            if bank_buy == bank_sell == "-----":
                continue

            label = cells[currency_column]
            quote = re.fullmatch(r"([1-9][0-9]*)\s+([A-Z]{3})", label)
            if quote is None or quote[2] in rates:
                raise ValueError(f"Invalid or duplicate Citi Handlowy currency quote: {label}")
            quantity = int(quote[1])
            currency = quote[2]

            buy = Decimal(bank_sell.replace(",", "."))
            sell = Decimal(bank_buy.replace(",", "."))
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid Citi Handlowy buy/sell rates for {currency}")

            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        return rates
