import unittest
from decimal import Decimal
from unittest.mock import patch

from curl_cffi.requests import Response

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, AliorProvider

PAGE = """
<table class="currencies-table responsive">
  <thead>
    <tr>
      <th rowspan="2">Kraj</th><th rowspan="2">Waluta</th><th rowspan="2">Symbol</th>
      <th colspan="4">Dewizy</th><th colspan="4">Pieniądze</th><th rowspan="2">Średnia NBP</th>
    </tr>
    <tr>
      <th>Skup</th><th>Sprzedaż</th><th>Zmiany %</th><th>Spread %</th>
      <th>Skup</th><th>Sprzedaż</th><th>Zmiany %</th><th>Spread %</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td></td><td>jen****</td><td>1 JPY</td><td>2,4547</td><td>2,6591</td>
      <td>0</td><td>0</td><td>2,4547</td><td>2,6591</td><td>0</td><td>0</td><td>2,5589</td>
    </tr>
    <tr>
      <td></td><td>jen</td><td>100 JPY</td><td>2,4414</td><td>2,6725</td>
      <td>0</td><td>0</td><td>2,4000</td><td>2,7000</td><td>0</td><td>0</td><td>2,5589</td>
    </tr>
    <tr>
      <td></td><td>euro</td><td>1 EUR</td><td>4,2564</td><td>4,6578</td>
      <td>0</td><td>0</td><td>4,2000</td><td>4,7000</td><td>0</td><td>0</td><td>4,4559</td>
    </tr>
  </tbody>
</table>
"""


class AliorProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.alior.requests.get")
    def test_uses_standard_noncash_quotes_and_normalizes_per_unit(self, get):
        response = Response()
        response.status_code = 200
        response.content = PAGE.encode()
        get.return_value = response

        self.assertIn(AliorProvider, PROVIDERS)
        self.assertEqual(
            AliorProvider.get_rates(),
            {
                "JPY": ExchangeRate(buy=Decimal("0.026725"), sell=Decimal("0.024414")),
                "EUR": ExchangeRate(buy=Decimal("4.6578"), sell=Decimal("4.2564")),
            },
        )
        get.assert_called_once_with(
            "https://www.aliorbank.pl/dodatkowe-informacje/informacje/kursy-walut.html",
            timeout=30,
        )
