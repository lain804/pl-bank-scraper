import re
from datetime import date, timedelta
from decimal import Decimal

from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider

from bank_scraper.constants import USER_AGENT

class CreditAgricoleProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        url = "https://www.credit-agricole.pl/currency-api/currency-last-day-rate-table"
        today = date.today()
        for days_back in range(8):
            lookup_date = today - timedelta(days=days_back)
            response = requests.post(
                url,
                data={
                    "date": lookup_date.isoformat(),
                    # hardcoded into the form
                    "client": "30",
                    # magic hardcoded key
                    "key": "55899c683f9429a3d8fb4d06c50a19cc",
                },
                timeout=30,
                headers={
                    "User-Agent": USER_AGENT
                }
            )
            response.raise_for_status()
            payload = response.json(parse_float=Decimal)
            if not isinstance(payload, (dict, list)):
                raise ValueError("Expected a Credit Agricole exchange rate table")
            if payload:
                break
        else:
            raise ValueError("No Credit Agricole exchange rate tables for today or the previous 7 days")

        rows = payload.values() if isinstance(payload, dict) else payload
        rates: Rates = {}
        for row in rows:
            label = row["code"].strip()
            quote = re.fullmatch(r"(?:([1-9][0-9]*)\s+)?([A-Z]{3})", label)
            if quote is None:
                raise ValueError(f"Invalid Credit Agricole currency quote: {label}")
            units, currency = quote.groups()
            if currency in rates:
                raise ValueError(f"Duplicate Credit Agricole currency quote: {label}")

            buy = Decimal(str(row["sell"]))
            sell = Decimal(str(row["buy"]))
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid Credit Agricole buy/sell rates for {currency}")

            quantity = int(units) if units is not None else 1
            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        return rates
