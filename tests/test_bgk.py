import unittest
from decimal import Decimal
from unittest.mock import patch

from scrapling import Selector

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, BgkProvider


RATES_PAGE = """
<meta charset="utf-8">
<table>
  <thead>
    <tr><th rowspan="2">Waluta</th><th rowspan="2">Kraj</th><th colspan="2">Tabela dla dewiz</th></tr>
    <tr><th>kupno</th><th>sprzedaż</th></tr>
  </thead>
  <tbody>
    <tr><td>EUR</td><td>UGW</td><td>4.2995</td><td><span>4.6206</span></td></tr>
    <tr><td>100HUF</td><td>Węgry</td><td>1,1501</td><td>1,2360</td></tr>
    <tr><td>RUB <sup><a href="#footnote">1</a></sup></td><td>Rosja</td><td>0.0477</td><td>0.0513</td></tr>
  </tbody>
</table>
<table><tr><th>Waluta</th><th>Kupno</th><th>Sprzedaż</th></tr><tr><td>EUR</td><td>4</td><td>5</td></tr></table>
""".encode()


class BgkProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.bgk.StealthyFetcher.fetch")
    def test_registered_provider_parses_bank_quotes_per_currency_unit(self, fetch):
        fetch.return_value.status = 200
        fetch.return_value.xpath = Selector(content=RATES_PAGE).xpath

        self.assertIn(BgkProvider, PROVIDERS)
        self.assertEqual(BgkProvider.get_rates(), {
            "EUR": ExchangeRate(buy=Decimal("4.6206"), sell=Decimal("4.2995")),
            "HUF": ExchangeRate(buy=Decimal("0.01236"), sell=Decimal("0.011501")),
            "RUB": ExchangeRate(buy=Decimal("0.0513"), sell=Decimal("0.0477")),
        })
        fetch.assert_called_once_with(BgkProvider.URL, solve_cloudflare=True)

    @patch("bank_scraper.providers.bgk.StealthyFetcher.fetch")
    def test_http_block_is_reported(self, fetch):
        fetch.return_value.status = 403

        with self.assertRaisesRegex(RuntimeError, "403"):
            BgkProvider.get_rates()

    def test_unexpected_page_or_malformed_rate_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Expected one BGK exchange rate table"):
            BgkProvider.parse_rates(b"<html><h1>Unexpected page</h1></html>")
        with self.assertRaisesRegex(ValueError, "Invalid BGK buy/sell rates for EUR"):
            BgkProvider.parse_rates(RATES_PAGE.replace(b"4.6206", b"unknown"))
