import re
from decimal import Decimal, InvalidOperation

from scrapling import Selector
from scrapling.fetchers import StealthyFetcher

from bank_scraper.models import ExchangeRate, Rates
from bank_scraper.providers.base import RateProvider

class BgkProvider(RateProvider):
    URL = "https://www.bgk.pl/informacje/kursy-walut/"

    @classmethod
    def get_rates(cls) -> Rates:
        page = StealthyFetcher.fetch(
            cls.URL,
            solve_cloudflare=True
        )
        if not 200 <= page.status < 300:
            raise RuntimeError(f"BGK request failed with HTTP {page.status}")
        return cls._parse_rates(page)

    @classmethod
    def parse_rates(cls, html: bytes) -> Rates:
        return cls._parse_rates(Selector(content=html))

    @staticmethod
    def _parse_rates(page: Selector) -> Rates:
        tables = page.xpath("//table[.//tr/th[normalize-space(.) = 'Tabela dla dewiz']]")
        if len(tables) != 1:
            raise ValueError("Expected one BGK exchange rate table")

        rates: Rates = {}
        for row in tables[0].xpath("./tbody/tr[td] | ./tr[td]"):
            cells = row.xpath("./td | ./th")
            if len(cells) != 4:
                raise ValueError("Unexpected BGK exchange rate row")

            symbol = "".join(cells[0].xpath(".//text()[not(ancestor::sup)]").getall()).strip()
            match = re.fullmatch(r"([1-9][0-9]*)?\s*([A-Z]{3})", symbol)
            if match is None or match[2] in rates:
                raise ValueError(f"Invalid or duplicate BGK currency: {symbol}")
            quantity = Decimal(match[1] or "1")
            currency = match[2]

            try:
                # BGK labels each quote from the bank's perspective.
                sell, buy = (
                    Decimal(cell.get_all_text(separator="", strip=True).replace(",", "."))
                    for cell in cells[2:]
                )
            except InvalidOperation as exc:
                raise ValueError(f"Invalid BGK buy/sell rates for {currency}") from exc
            if not (buy.is_finite() and sell.is_finite() and buy >= sell > 0):
                raise ValueError(f"Invalid BGK buy/sell rates for {currency}")

            rates[currency] = ExchangeRate(buy=buy / quantity, sell=sell / quantity)

        if not rates:
            raise ValueError("No BGK exchange rates")
        return rates
