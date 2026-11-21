import json
import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import call, patch

from curl_cffi.requests import Response

from bank_scraper.constants import USER_AGENT
from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, CreditAgricoleProvider


def json_response(payload):
    response = Response()
    response.status_code = 200
    response.content = json.dumps(payload).encode()
    return response


class CreditAgricoleProviderTests(unittest.TestCase):
    @patch("bank_scraper.providers.credit_agricole.requests.post")
    @patch("bank_scraper.providers.credit_agricole.date")
    def test_posts_corporate_form_and_normalizes_the_quoted_units(self, calendar, post):
        calendar.today.return_value = date(2026, 11, 21)
        rows = [
            {"code": "EUR", "buy": 4.3063, "sell": 4.5727},
            {"code": "100 JPY", "buy": 2.4645, "sell": 2.6169},
            {"code": "100 HUF", "buy": 1.1533, "sell": 1.2247},
        ]
        expected = {
            "EUR": ExchangeRate(buy=Decimal("4.5727"), sell=Decimal("4.3063")),
            "JPY": ExchangeRate(buy=Decimal("0.026169"), sell=Decimal("0.024645")),
            "HUF": ExchangeRate(buy=Decimal("0.012247"), sell=Decimal("0.011533")),
        }
        self.assertIn(CreditAgricoleProvider, PROVIDERS)
        for payload in (rows, {row["code"]: row for row in rows}):
            with self.subTest(payload_type=type(payload).__name__):
                post.reset_mock()
                post.side_effect = [json_response([]), json_response(payload)]

                self.assertEqual(CreditAgricoleProvider.get_rates(), expected)
                self.assertEqual(
                    post.call_args_list,
                    [
                        call(
                            "https://www.credit-agricole.pl/currency-api/currency-last-day-rate-table",
                            data={
                                "date": lookup_date,
                                "client": "30",
                                "key": "55899c683f9429a3d8fb4d06c50a19cc",
                            },
                            timeout=30,
                            headers={"User-Agent": USER_AGENT},
                        )
                        for lookup_date in ("2026-11-21", "2026-11-20")
                    ],
                )
