import json
from datetime import datetime, timedelta
from decimal import Decimal
from sys import exit
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from curl_cffi import requests
from loguru import logger

from bank_scraper.constants import EXIT_FAILURE
from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider

logger = logger.bind(provider="ING")

class IngProvider(RateProvider):
    @staticmethod
    def get_rates() -> Rates:
        base_url = "https://www.ing.pl"

        try:
            with requests.Session(impersonate="chrome") as session:
                response = session.get(f"{base_url}/kursy-walut", timeout=30)
                response.raise_for_status()
                logger.debug(f"{response.url} {response.status_code} {response.response_size}")

                soup = BeautifulSoup(markup=response.text, features="lxml")
                component = soup.select_one(".exchange_rates[data-js-parameters]")
                if component is None:
                    raise ValueError("Exchange-rates component not found")

                config = json.loads(component["data-js-parameters"])
                endpoint = urljoin(base_url, config["getChartTableAsJsonAction"])
                active_tab = component.select_one('.tab_menuItem[aria-selected="true"]')
                date_input = component.select_one('input[id$="_date"]')
                if active_tab is None or date_input is None:
                    raise ValueError("Could not read the selected category or date")

                category = active_tab["data-category-id"]
                start_date = datetime.strptime(date_input["value"], "%d.%m.%Y").date()
                params = {"categoryId": category}
                table = component.select_one(".tableNumberSelect[data-value]")
                if category != "3" and table is not None:
                    params["tableName"] = table["data-value"]

                for days_back in range(8):
                    request_date = start_date - timedelta(days=days_back)
                    response = session.get(
                        endpoint,
                        params={**params, "date": request_date.isoformat()},
                        timeout=30,
                    )
                    response.raise_for_status()
                    logger.debug(f"{response.url} {response.status_code} {response.response_size}")
                    currencies = response.json()
                    if not isinstance(currencies, list):
                        raise TypeError("Expected a list of ING exchange rates")
                    if currencies:
                        break
                else:
                    raise ValueError("No rates found for the selected date or the previous 7 days")

            rates: Rates = {}
            for currency in currencies:
                quantity = Decimal(str(currency["quantity"]))
                if not quantity.is_finite() or quantity <= 0:
                    raise ValueError("Currency quantity must be a positive finite number")

                rate = ExchangeRate(
                    buy=Decimal(str(currency["valueSell"])) / quantity,
                    sell=Decimal(str(currency["valueBuy"])) / quantity,
                )
                if rate.buy == Decimal(0) and rate.sell == Decimal(0):
                    continue
                rates[currency["symbol"]] = rate

            return rates
        except Exception:
            logger.exception("Failed to get ING exchange rates")
            exit(EXIT_FAILURE)
