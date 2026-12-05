import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock, call, patch

from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, BosBankProvider


class BosBankProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.bosbank.StealthyFetcher.fetch")
    @patch("bank_scraper.providers.bosbank.datetime")
    def test_fetches_each_date_through_seventh_day_and_uses_cash_quotes(self, clock, fetch):
        today = datetime(2026, 11, 26)
        clock.now.return_value = today
        page = """
            <table><thead>
                <tr><th>Kraj</th><th>Waluta</th><th>Ilość</th><th>Dewizy</th>
                    <th>Pieniądze</th><th>Kurs średni NBP</th></tr>
                <tr><th>Kupno</th><th>Sprzedaż</th><th>Spread</th><th>Kupno</th>
                    <th>Sprzedaż</th></tr>
            </thead><tbody>
                <tr><td>Strefa Euro</td><td>Euro</td><td>EUR</td><td>1</td>
                    <td>4.20</td><td>4.40</td><td>0,20</td><td>4.10</td><td>4.50</td><td>4.30</td></tr>
                <tr><td>Japonia</td><td>Jen</td><td>JPY</td><td>100</td>
                    <td>2.42</td><td>2.58</td><td>0,16</td><td>2,40</td><td>2,60</td><td>2.50</td></tr>
                <tr><td>Węgry</td><td>Forint</td><td>HUF</td><td>100</td>
                    <td>1.10</td><td>1.20</td><td>0,10</td><td>0,000000</td><td>0,000000</td><td>1.15</td></tr>
            </tbody></table>
        """
        fetch.side_effect = [
            Mock(status=200, html_content='<div class="exchange-rates__empty"></div>'),
            *[Mock(status=404) for _ in range(6)],
            Mock(status=200, html_content=page),
        ]

        self.assertIn(BosBankProvider, PROVIDERS)
        self.assertEqual(BosBankProvider.get_rates(), {
            "EUR": ExchangeRate(buy=Decimal("4.50"), sell=Decimal("4.10")),
            "JPY": ExchangeRate(buy=Decimal("0.026"), sell=Decimal("0.024")),
        })
        self.assertEqual(fetch.call_args_list, [
            call(
                f"https://www.bosbank.pl/kursy-walut/{(today.date() - timedelta(days=days_back)).isoformat()}",
                solve_cloudflare=True,
            )
            for days_back in range(8)
        ])

    @patch("bank_scraper.providers.bosbank.StealthyFetcher.fetch")
    def test_stops_after_seven_previous_days(self, fetch):
        fetch.return_value.status = 404

        with self.assertRaisesRegex(ValueError, "previous 7 days"):
            BosBankProvider.get_rates()

        self.assertEqual(fetch.call_count, 8)

    @patch("bank_scraper.providers.bosbank.StealthyFetcher.fetch")
    def test_reports_http_block(self, fetch):
        fetch.return_value.status = 403

        with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
            BosBankProvider.get_rates()

        self.assertEqual(fetch.call_count, 1)
