import json
import unittest
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

from curl_cffi.requests import Response

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, NestProvider


class NestProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.nest.requests.get")
    @patch("bank_scraper.providers.nest.datetime")
    def test_requests_basic_rates_and_normalizes_each_quote(self, clock, get):
        clock.now.return_value = datetime(2026, 11, 21, 16, 59, 42)
        response = Response()
        response.status_code = 200
        response.content = json.dumps({
            "type": "Basic",
            "updateTime": "2026-11-20T16:30:08",
            "isPreviousDay": True,
            "table": [
                {"symbol": "EUR", "unit": "1", "buy": 4.225, "sell": 4.6569},
                {"symbol": "HUF", "unit": "100", "buy": 1.135, "sell": 1.251},
            ],
        }).encode()
        get.return_value = response

        self.assertIn(NestProvider, PROVIDERS)
        self.assertEqual(
            NestProvider.get_rates(),
            {
                "EUR": ExchangeRate(buy=Decimal("4.6569"), sell=Decimal("4.225")),
                "HUF": ExchangeRate(buy=Decimal("0.01251"), sell=Decimal("0.01135")),
            },
        )
        get.assert_called_once_with(
            "https://api2.nestbank.pl/currency-service/currency-services/resources/currency",
            params={"date": "2026-11-21 16:59", "type": "Basic"},
            headers={"Origin": "https://nestbank.pl"},
            timeout=30,
        )
