import unittest
from decimal import Decimal
from unittest.mock import patch

from curl_cffi.requests import Response

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, DnbProvider

TABLE = """
<table class="kurs-tabela responsive">
  <caption class="sr-only">{caption}</caption>
  <tr><th>Nazwa waluty</th><th>Kod waluty</th><th>Kupno</th><th>Sprzedaż</th></tr>
  <tr><td>Euro</td><td>EUR</td><td>{bank_buy}</td><td>{bank_sell}</td></tr>
</table>
"""


class DnbProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.dnb.requests.get")
    def test_reads_customer_cash_rates_from_the_cash_table(self, get):
        noncash = TABLE.format(caption="Transakcje bezgotówkowe", bank_buy="4.2106", bank_sell="4.5849")
        cash = TABLE.format(caption="Transakcje gotówkowe", bank_buy="4.1883", bank_sell="4.6339")
        response = Response()
        response.status_code = 200
        response.content = (noncash + cash).encode()
        get.return_value = response

        self.assertIn(DnbProvider, PROVIDERS)
        self.assertEqual(
            DnbProvider.get_rates(),
            {"EUR": ExchangeRate(buy=Decimal("4.6339"), sell=Decimal("4.1883"))},
        )
        get.assert_called_once_with("https://www.dnb.pl/pl/kursy-walut", timeout=30)
