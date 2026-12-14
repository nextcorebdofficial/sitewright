# Decisions

| Choice | Reason |
|---|---|
| Static HTML, CSS and JavaScript, no framework | One page; loads fast; nothing to build |
| FastAPI and SQLite | One small service and one file of data; easy to host and back up |
| Prices only on the server | The browser cannot change what an order costs |
| Pay at pickup | No card data to handle in a demo |
| Admin by a single token in the environment | One user (the baker); off until a token is set |

Cost to run: a small server or free tier; confirm current limits with the provider.

Design tokens: paper #fbf6ee, ink #2b1d14, crust #a84d17; Georgia headings, system sans text; 10px radius.
