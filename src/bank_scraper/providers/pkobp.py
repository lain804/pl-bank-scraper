import datetime
from decimal import Decimal
from datetime import date

from curl_cffi import requests
from bs4 import BeautifulSoup
from bs4.element import PageElement
from loguru import logger

from bank_scraper.providers.base import RateProvider
from bank_scraper.models import (
    ExchangeRate,
    Rates
)
from bank_scraper.constants import *

logger = logger.bind(provider="PKO_BP")

class PkoBpProvider(RateProvider):
    @staticmethod
    def get_rates():
        url = "https://www.pkobp.pl/api/modules/fxrates/main/table"
        table_ids = []
        for days_back in range(8):
            request_date = datetime.date.today() - datetime.timedelta(days=days_back)
            try:
                r = requests.get(
                    url=url,
                    params={"date": request_date.isoformat()}
                )
                r.raise_for_status()
                logger.debug(f"{r.url} {r.status_code} {r.response_size}")
                table_ids = r.json()
            except Exception as e:
                logger.exception(f"Failed to get table id for {request_date}: {e}")
                exit(EXIT_FAILURE)

            if not isinstance(table_ids, list) or len(table_ids) > 0:
                break
        else:
            logger.error("No table IDs returned for today or the previous 7 days")
            exit(EXIT_FAILURE)

        table_id = table_ids[0]["id"]

        try:
            r = requests.get(
                url="https://www.pkobp.pl/api/modules/fxrates/main/rates",
                params={
                    "table-id": table_id
                }
            )
            r.raise_for_status()
            logger.debug(f"{r.url} {r.status_code} {r.response_size}")
        except Exception as e:
            logger.exception(f"Failed to get rates for table id {table_id}: {e}")
            exit(EXIT_FAILURE)

        currency_list = r.json()

        rates: Rates = {}

        for currency in currency_list:
            rate = ExchangeRate(
                buy=Decimal(currency["sale"]),
                sell=Decimal(currency["buy"])
            )
            if rate.buy == Decimal("0") and rate.sell == Decimal("0"):
                continue
            rates[currency["currency_code"]] = rate

        return rates
