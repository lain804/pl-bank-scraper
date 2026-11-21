import unittest
from decimal import Decimal
from unittest.mock import patch

from curl_cffi.requests import Response

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, BnpParibasProvider

PAGE = """
<table class="rates_table default-table">
  <thead>
    <tr><th>Kraj</th><th>Waluta</th><th>Kupno</th><th>Sprzedaż</th><th>Spread</th></tr>
  </thead>
  <tbody>
    <tr><td>Japonia</td><td>100&nbsp;JPY</td><td>2,4543</td><td>2,6455</td><td>0,1912</td></tr>
    <tr><td>Strefa Euro</td><td>1 EUR</td><td>4,2518</td><td>4,6430</td><td>0,3912</td></tr>
  </tbody>
</table>
"""


class BnpParibasProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.bnpparibas.requests.get")
    def test_converts_bank_quotes_to_per_unit_customer_rates(self, get):
        response = Response()
        response.status_code = 200
        response.content = PAGE.encode()
        get.return_value = response

        self.assertIn(BnpParibasProvider, PROVIDERS)
        self.assertEqual(
            BnpParibasProvider.get_rates(),
            {
                "JPY": ExchangeRate(buy=Decimal("0.026455"), sell=Decimal("0.024543")),
                "EUR": ExchangeRate(buy=Decimal("4.6430"), sell=Decimal("4.2518")),
            },
        )
        get.assert_called_once_with("https://www.bnpparibas.pl/kursy-walut", timeout=30)
