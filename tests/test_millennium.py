import json
import unittest
from decimal import Decimal
from unittest.mock import patch

from curl_cffi.requests import Response

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, MillenniumProvider


class MillenniumProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.millennium.requests.get")
    def test_uses_latest_standard_rates_and_normalizes_the_quoted_units(self, get):
        jpy = {
            "currency": "JPY (1)",
            "currencyCode": "JPY",
            "foreignExchangeBuy": 0.024622,
            "foreignExchangeSale": 0.026540,
            "moneyBuy": 0.02,
            "moneySale": 0.03,
        }
        huf = {
            "currency": "HUF (100)",
            "currencyCode": "HUF",
            "foreignExchangeBuy": 1.1490,
            "foreignExchangeSale": 1.2385,
            "companyDevisesBuy": 1.1610,
            "companyDevisesSale": 1.2328,
        }
        tables = [
            {"timeStamp": "2026-11-20T13:49:08Z", "items": [jpy, huf]},
            {"timeStamp": "2026-11-20T07:39:20Z", "items": [{**jpy, "foreignExchangeSale": 0.026368}]},
        ]
        response = Response()
        response.status_code = 200
        response.content = json.dumps(tables).encode()
        get.return_value = response

        self.assertIn(MillenniumProvider, PROVIDERS)
        self.assertEqual(
            MillenniumProvider.get_rates(),
            {
                "JPY": ExchangeRate(buy=Decimal("0.026540"), sell=Decimal("0.024622")),
                "HUF": ExchangeRate(buy=Decimal("0.012385"), sell=Decimal("0.011490")),
            },
        )
        get.assert_called_once_with(
            "https://portal.api.bankmillennium.pl/bm/app/portal/views/public/fxrates/getFxRates",
            params={"language": "pl"},
            timeout=30,
        )
