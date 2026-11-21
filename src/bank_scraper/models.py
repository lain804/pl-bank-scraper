from dataclasses import dataclass
from decimal import Decimal

@dataclass
class ExchangeRate:
    buy: Decimal # Customer buys at this rate
    sell: Decimal # Customer sells at this rate

Rates = dict[str, ExchangeRate]
