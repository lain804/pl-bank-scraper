import unittest
from decimal import Decimal
from unittest.mock import patch

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, VeloBankProvider


class VeloBankProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.velobank.requests.get")
    def test_standard_cash_table_returns_customer_rates_per_unit(self, get):
        get.return_value.text = """
            <div class="exchange-table-panel" data-type="TK_PRIVATE">
                <div class="tabs-panel" id="pieniadze-private"><table></table></div>
            </div>
            <div class="exchange-table-panel" data-type="GETIN_BASE_EXCHANGE_RATE_TABLE">
                <div class="tabs-panel" id="dewizy-standard"><table></table></div>
                <div class="tabs-panel" id="pieniadze-standard">
                    <table><tbody>
                        <tr class="row-header"><td>Kraj</td><td>Symbol waluty (JM)</td>
                            <td>Kupno</td><td>Sprzedaż</td><td>Kurs średni NBP (FIXING)</td></tr>
                        <tr><td>Euro</td><td>EUR (1)</td><td>4.20 <i></i></td>
                            <td>4.50 <i></i></td><td>4.30</td></tr>
                        <tr><td>Japonia</td><td>JPY (100)</td><td>2.4592</td>
                            <td>2.6656</td><td>2.5500</td></tr>
                    </tbody></table>
                </div>
            </div>
        """

        self.assertIn(VeloBankProvider, PROVIDERS)
        self.assertEqual(VeloBankProvider.get_rates(), {
            "EUR": ExchangeRate(buy=Decimal("4.50"), sell=Decimal("4.20")),
            "JPY": ExchangeRate(buy=Decimal("0.026656"), sell=Decimal("0.024592")),
        })
        get.assert_called_once_with("https://www.velobank.pl/kursy-walut", timeout=30)
        get.return_value.raise_for_status.assert_called_once_with()
