import json
import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from curl_cffi.requests import Response

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, MbankProvider


def response(status, payload=None):
    result = Response()
    result.status_code = status
    result.content = json.dumps(payload).encode()
    return result


class MbankProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.mbank.requests.get")
    @patch("bank_scraper.providers.mbank.date")
    def test_falls_back_and_normalizes_the_latest_table_rates(self, calendar, get):
        calendar.today.return_value = date(2026, 11, 22)
        usd = {
            "currency": "USD",
            "date": "2026-11-20",
            "time": "16:30:00",
            "refNumber": 1,
            "purchaseRate": 3.9318,
            "sellingRate": 4.175,
        }
        jpy = {
            **usd,
            "currency": "JPY",
            "refNumber": 100,
            "purchaseRate": 2.4769,
            "sellingRate": 2.6301,
        }
        earlier_usd = {**usd, "time": "08:00:00", "sellingRate": 4.16}
        get.side_effect = [
            response(404),
            response(200, {"items": []}),
            response(200, {"items": [earlier_usd, usd, jpy]}),
        ]

        self.assertIn(MbankProvider, PROVIDERS)
        self.assertEqual(
            MbankProvider.get_rates(),
            {
                "USD": ExchangeRate(buy=Decimal("4.175"), sell=Decimal("3.9318")),
                "JPY": ExchangeRate(buy=Decimal("0.026301"), sell=Decimal("0.024769")),
            },
        )
        base = "https://www.mbank.pl/api/exchange-rates/exchange_rates_date"
        self.assertEqual(
            [call.args[0] for call in get.call_args_list],
            [f"{base}_2026-11-{day}.json" for day in (22, 21, 20)],
        )

    @patch("bank_scraper.providers.mbank.requests.get")
    @patch("bank_scraper.providers.mbank.date")
    def test_stops_after_seven_previous_days(self, calendar, get):
        calendar.today.return_value = date(2026, 11, 22)
        get.return_value = response(404)

        with self.assertRaisesRegex(ValueError, "previous 7 days"):
            MbankProvider.get_rates()

        self.assertEqual(get.call_count, 8)
        self.assertTrue(get.call_args.args[0].endswith("_2026-11-15.json"))
