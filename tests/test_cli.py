import json
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from io import StringIO
from unittest.mock import Mock, patch

from bank_scraper.cli import main
from bank_scraper.models import ExchangeRate


class CliTests(unittest.TestCase):
    @patch("bank_scraper.cli.logger")
    def test_serializes_rates_as_nested_json(self, logger):
        provider = Mock()
        provider.get_rates.return_value = {
            "EUR": ExchangeRate(buy=Decimal("4.20"), sell=Decimal("4.10")),
        }
        output = StringIO()
        with patch("bank_scraper.cli.PROVIDERS", [provider]), redirect_stdout(output):
            main()

        self.assertEqual(json.loads(output.getvalue()), {"EUR": {"buy": "4.20", "sell": "4.10"}})
