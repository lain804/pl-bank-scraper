import re
from datetime import date, time, timedelta
from decimal import Decimal

from curl_cffi import requests

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider


class MbankProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        base_url = "https://www.mbank.pl/api/exchange-rates/exchange_rates"
        today = date.today()
        for days_back in range(8):
            rate_date = (today - timedelta(days=days_back)).isoformat()
            response = requests.get(f"{base_url}_date_{rate_date}.json", timeout=30)
            if response.status_code == 404:
                continue
            response.raise_for_status()
            rows = response.json(parse_float=Decimal)["items"]
            if not isinstance(rows, list):
                raise ValueError("Expected a list of mBank exchange rates")
            if rows:
                break
        else:
            raise ValueError("No mBank exchange rate tables for today or the previous 7 days")

        latest = max(time.fromisoformat(row["time"]) for row in rows if row["date"] == rate_date)
        rates: Rates = {}
        for row in rows:
            if row["date"] != rate_date or time.fromisoformat(row["time"]) != latest:
                continue

            currency = row["currency"]
            quantity = row["refNumber"]
            if not re.fullmatch(r"[A-Z]{3}", currency) or currency in rates:
                raise ValueError(f"Invalid or duplicate mBank currency: {currency}")
            if type(quantity) is not int or quantity <= 0:
                raise ValueError(f"Invalid mBank reference quantity for {currency}")

            buy = Decimal(str(row["sellingRate"]))
            sell = Decimal(str(row["purchaseRate"]))
            if buy == sell == 0:
                continue
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid mBank buy/sell rates for {currency}")

            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        if not rates:
            raise ValueError(f"No mBank exchange rates for {rate_date} {latest}")

        return rates
