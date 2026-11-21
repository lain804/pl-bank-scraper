import unittest
from decimal import Decimal
from unittest.mock import MagicMock, patch

from bank_scraper.constants import EXIT_FAILURE
from bank_scraper.models import ExchangeRate
from bank_scraper.providers import PROVIDERS, IngProvider

PAGE = """
<div class="exchange_rates"
     data-js-parameters='{"getChartTableAsJsonAction": "/rates/table"}'>
    <div class="tab_menuItem" aria-selected="true" data-category-id="1"></div>
    <input id="rates_date" value="14.11.2026">
    <div class="tableNumberSelect" data-value="16:00"></div>
</div>
"""


class IngProviderTests(unittest.TestCase):
    def setUp(self):
        session_patch = patch("bank_scraper.providers.ing.requests.Session")
        self.session_factory = session_patch.start()
        self.addCleanup(session_patch.stop)
        self.session = self.session_factory.return_value.__enter__.return_value
        logger_patch = patch("bank_scraper.providers.ing.logger")
        self.logger = logger_patch.start()
        self.addCleanup(logger_patch.stop)

    def responses(self, *payloads, page=PAGE):
        page_response = MagicMock(text=page)
        responses = [page_response]
        for payload in payloads:
            response = MagicMock()
            response.json.return_value = payload
            responses.append(response)
        self.session.get.side_effect = responses

    def assert_failure(self):
        with self.assertRaises(SystemExit) as error:
            IngProvider.get_rates()
        self.assertEqual(error.exception.code, EXIT_FAILURE)
        self.logger.exception.assert_called_once()
        self.session_factory.return_value.__exit__.assert_called_once()

    def test_registered(self):
        self.assertIn(IngProvider, PROVIDERS)

    def test_customer_rates_normalized_to_one_unit(self):
        self.responses([
            {"symbol": "EUR", "quantity": 1, "valueBuy": 4.2519, "valueSell": 4.5603},
            {"symbol": "JPY", "quantity": 100, "valueBuy": 2.4068, "valueSell": 2.5812},
            {"symbol": "HUF", "quantity": 100, "valueBuy": 1.1641, "valueSell": 1.2485},
            {"symbol": "ZERO", "quantity": 1, "valueBuy": 0, "valueSell": 0},
            {"symbol": "ONE", "quantity": 1, "valueBuy": 0, "valueSell": 1},
        ])
        rates = IngProvider.get_rates()
        self.assertEqual(rates["EUR"], ExchangeRate(Decimal("4.5603"), Decimal("4.2519")))
        self.assertEqual(rates["JPY"], ExchangeRate(Decimal("0.025812"), Decimal("0.024068")))
        self.assertEqual(rates["HUF"], ExchangeRate(Decimal("0.012485"), Decimal("0.011641")))
        self.assertNotIn("ZERO", rates)
        self.assertIn("ONE", rates)
        self.session_factory.assert_called_once_with(impersonate="chrome")
        self.session.get.assert_called_with(
            "https://www.ing.pl/rates/table",
            params={"categoryId": "1", "tableName": "16:00", "date": "2026-11-14"},
            timeout=30,
        )

    def test_falls_back_from_selected_date(self):
        self.responses([], [{"symbol": "EUR", "quantity": 1, "valueBuy": 4, "valueSell": 5}])
        self.assertIn("EUR", IngProvider.get_rates())
        calls = self.session.get.call_args_list[1:]
        self.assertEqual([call.kwargs["params"]["date"] for call in calls], ["2026-11-14", "2026-11-13"])

    def test_category_three_omits_table_name(self):
        self.responses(
            [{"symbol": "EUR", "quantity": 1, "valueBuy": 4, "valueSell": 5}],
            page=PAGE.replace('data-category-id="1"', 'data-category-id="3"'),
        )
        IngProvider.get_rates()
        self.assertNotIn("tableName", self.session.get.call_args.kwargs["params"])

    def test_no_rates_exits_after_eight_dates(self):
        self.responses(*([[]] * 8))
        self.assert_failure()
        calls = self.session.get.call_args_list[1:]
        self.assertEqual(len(calls), 8)
        self.assertEqual(calls[-1].kwargs["params"]["date"], "2026-11-07")

    def test_missing_component_exits(self):
        self.responses(page="<html></html>")
        self.assert_failure()

    def test_invalid_configuration_exits(self):
        self.responses(page=PAGE.replace('{"getChartTableAsJsonAction": "/rates/table"}', "invalid"))
        self.assert_failure()

    def test_request_failure_exits(self):
        self.session.get.side_effect = RuntimeError("Request failed")
        self.assert_failure()

    def test_http_failure_exits(self):
        response = MagicMock()
        response.raise_for_status.side_effect = RuntimeError("HTTP error")
        self.session.get.return_value = response
        self.assert_failure()

    def test_invalid_payload_exits(self):
        self.responses({"error": "Unavailable"})
        self.assert_failure()

    def test_malformed_currency_exits(self):
        self.responses([{"symbol": "EUR"}])
        self.assert_failure()

    def test_zero_quantity_exits(self):
        self.responses([{"symbol": "EUR", "quantity": 0, "valueBuy": 4, "valueSell": 5}])
        self.assert_failure()


if __name__ == "__main__":
    unittest.main()
