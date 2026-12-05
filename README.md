# Bank Scraper

Collects currency buy/sell rates in PLN from Pekao, Erste, PKO BP, ING, mBank, BNP Paribas, Alior Bank, Bank Millennium, DNB, Credit Agricole, Nest Bank, BGK, Citi Handlowy, VeloBank, and BOŚ Bank.

From the project directory, run:

```sh
uv run scrapling install
uv run bank-scraper
```
Scrapling installs the browser dependencies for BGK and BOŚ Bank. The scraper prints the collected rates.


or

```sh
pip install .
scrapling install
```

and

```sh
python -m bank_scraper
```

To parse a saved copy of the BGK rates page, pass its bytes to `BgkProvider.parse_rates()`.
