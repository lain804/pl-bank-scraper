import re
from decimal import Decimal

from bs4 import BeautifulSoup
from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class VeloBankProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        response = requests.get("https://www.velobank.pl/kursy-walut", timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        table = soup.select_one(
            '.exchange-table-panel[data-type="GETIN_BASE_EXCHANGE_RATE_TABLE"] '
            '.tabs-panel[id^="pieniadze-"] table'
        )
        if table is None:
            raise ValueError("VeloBank cash exchange rate table not found")

        rows = table.select(":scope > tbody > tr")
        if len(rows) < 2:
            raise ValueError("No VeloBank cash exchange rates")
        header, *rate_rows = rows
        headers = [cell.get_text(strip=True) for cell in header.find_all("td", recursive=False)]
        currency_column = headers.index("Symbol waluty (JM)")
        bank_buy_column = headers.index("Kupno")
        bank_sell_column = headers.index("Sprzedaż")

        rates: Rates = {}
        for row in rate_rows:
            cells = [cell.get_text(strip=True) for cell in row.find_all("td", recursive=False)]
            if len(cells) != len(headers):
                raise ValueError("Unexpected VeloBank exchange rate row")

            label = cells[currency_column]
            quote = re.fullmatch(r"([A-Z]{3})\s+\(([1-9][0-9]*)\)", label)
            if quote is None or quote[1] in rates:
                raise ValueError(f"Invalid or duplicate VeloBank currency quote: {label}")
            currency = quote[1]
            quantity = int(quote[2])

            buy = Decimal(cells[bank_sell_column].replace(",", "."))
            sell = Decimal(cells[bank_buy_column].replace(",", "."))
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid VeloBank buy/sell rates for {currency}")

            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        return rates
