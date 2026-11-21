import re
from datetime import datetime
from decimal import Decimal

from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class MillenniumProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        url = "https://portal.api.bankmillennium.pl/bm/app/portal/views/public/fxrates/getFxRates"
        response = requests.get(url, params={"language": "pl"}, timeout=30)
        response.raise_for_status()

        tables = response.json(parse_float=Decimal)
        if not isinstance(tables, list) or not tables:
            raise ValueError("No Bank Millennium exchange rate tables")
        latest = max(tables, key=lambda table: datetime.fromisoformat(table["timeStamp"]))
        rows = latest["items"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("No rates in the latest Bank Millennium exchange rate table")

        rates: Rates = {}
        for row in rows:
            label = row["currency"]
            quote = re.fullmatch(r"([A-Z]{3}) \(([1-9][0-9]*)\)", label)
            if quote is None:
                raise ValueError(f"Invalid Bank Millennium currency quote: {label}")
            currency, units = quote.groups()
            if currency != row["currencyCode"] or currency in rates:
                raise ValueError(f"Invalid or duplicate Bank Millennium currency code: {currency}")

            buy = Decimal(str(row["foreignExchangeSale"]))
            sell = Decimal(str(row["foreignExchangeBuy"]))
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid Bank Millennium buy/sell rates for {currency}")

            quantity = int(units)
            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        return rates
