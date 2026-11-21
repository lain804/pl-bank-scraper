from curl_cffi import requests
from bs4 import BeautifulSoup
from decimal import Decimal
from bank_scraper.models import (
    Rates, 
    ExchangeRate
)
from bank_scraper.providers.base import RateProvider
from loguru import logger

logger = logger.bind(provider="ERSTE")

class ErsteProvider(RateProvider):
    @staticmethod
    def get_rates():
        response = requests.get('https://www.erste.pl/przydatne-informacje/kursy-walut')
        response.raise_for_status()

        soup = BeautifulSoup(
            markup=response.text,
            features="lxml"
        )

        currency_element_children = soup.find_all(
            "td",
            class_="exchangeRates__flag"
        )

        rates: Rates = {}

        for child in currency_element_children:
            currency = child.parent
            iso_currency = currency.find("button").get("data-symbol-id").upper()
            if rates.get(iso_currency) != None:
                continue

            bank_buy_price = currency.find(
                "td",
                class_="exchangeRates__buy"
            ).text

            bank_sell_price = currency.find(
                "td",
                class_="exchangeRates__sell"
            ).text

            rate = ExchangeRate(
                buy=Decimal(bank_sell_price),
                sell=Decimal(bank_buy_price)
            )

            if rate.buy == Decimal("0") and rate.sell == Decimal("0"):
                continue

            rates[iso_currency] = rate

        return rates