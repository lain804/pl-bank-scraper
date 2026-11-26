import json
import logging
import sys
from dataclasses import asdict

from loguru import logger

from bank_scraper.performance import measure_time
from bank_scraper.providers import PROVIDERS
from bank_scraper.providers import BosBankProvider

logging.getLogger("scrapling").setLevel(logging.WARNING)


@measure_time
def main():
    logger.remove()
    logger.add(sys.stderr, level="INFO")  

    for provider in PROVIDERS:
        print(provider.__name__)
        print(
            json.dumps(
                {currency: asdict(rate) for currency, rate in provider.get_rates().items()},
                indent=4,
                default=str
            )
        )

if __name__ == "__main__":
    main()
