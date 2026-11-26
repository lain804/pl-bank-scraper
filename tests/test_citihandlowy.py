import unittest
from decimal import Decimal
from unittest.mock import patch

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, CitiHandlowyProvider


class CitiHandlowyProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.citihandlowy.requests.get")
    def test_latest_cash_quotes_are_customer_rates_per_unit(self, get):
        rows = (
            ("2026-11-25", "16:00:00", "1 EUR", "4,10", "4,40"),
            ("2026-11-26", "15:31:08", "1 EUR", "4,20", "4,50"),
            ("2026-11-26", "15:31:08", "100 JPY", "2,40", "2,60"),
            ("2026-11-26", "15:31:08", "1 CZK", "-----", "-----"),
            ("2026-11-26", "8:31:08", "1 EUR", "4,30", "4,60"),
            ("2026-11-26", "8:31:08", "1 CZK", "0,17", "0,19"),
        )
        body = "".join(
            f"""<tr data-filter-values='{{"Data":"{day}","Godzina":"{time}"}}'>
                <td>{currency}</td><td>1,10</td><td>1,30</td>
                <td>{bank_buy}</td><td>{bank_sell}</td></tr>"""
            for day, time, currency, bank_buy, bank_sell in rows
        )
        response = get.return_value
        response.text = f"""
            <table class="grid-data__table">
                <thead><tr><th>Waluta</th><th>Dewizy kupno</th><th>Dewizy sprzedaż</th>
                    <th>Pieniądze kupno</th><th>Pieniądze sprzedaż</th></tr></thead>
                <tbody>{body}</tbody>
            </table>
        """

        self.assertIn(CitiHandlowyProvider, PROVIDERS)
        self.assertEqual(CitiHandlowyProvider.get_rates(), {
            "EUR": ExchangeRate(buy=Decimal("4.50"), sell=Decimal("4.20")),
            "JPY": ExchangeRate(buy=Decimal("0.026"), sell=Decimal("0.024")),
        })
        get.assert_called_once_with(
            "https://www.citihandlowy.pl/strefa-klienta/rynki-i-finanse/kursy-walut.html",
            timeout=30,
        )
        response.raise_for_status.assert_called_once_with()
