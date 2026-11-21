import re
from datetime import datetime
from decimal import Decimal

from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class NestProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        url = "https://api2.nestbank.pl/currency-service/currency-services/resources/currency"
        # shortcut: uses the host's local clock, use Warsaw time if deployed in another time zone.
        params = {"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "type": "Basic"}
        response = requests.get(
            url,
            params=params,
            headers={"Origin": "https://nestbank.pl"},
            timeout=30,
        )
        response.raise_for_status()

        rows = response.json(parse_float=Decimal)["table"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("No Nest Bank exchange rates")

        rates: Rates = {}
        for row in rows:
            currency = row["symbol"]
            if not re.fullmatch(r"[A-Z]{3}", currency) or currency in rates:
                raise ValueError(f"Invalid or duplicate Nest Bank currency: {currency}")

            quantity = Decimal(str(row["unit"]))
            if not (quantity.is_finite() and quantity > 0):
                raise ValueError(f"Invalid Nest Bank reference quantity for {currency}")

            buy = Decimal(str(row["sell"]))
            sell = Decimal(str(row["buy"]))
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid Nest Bank buy/sell rates for {currency}")

            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        return rates
