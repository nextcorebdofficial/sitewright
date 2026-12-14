# Decisions

| Choice | Reason |
|---|---|
| Static front end, FastAPI and SQLite | One small service, one data file |
| Stock is reserved at checkout for 15 minutes | Stops two buyers paying for the same piece |
| Test payment provider with signed messages | Shows the real integration shape without keys or card data |
| Prices and shipping only on the server | The browser cannot change an amount |

Design direction: "Garden" from the Sitewright design directions.
