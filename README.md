# Ledgerly — Business, in perspective

Ledgerly is a responsive business-management MVP for independent businesses. It brings everyday transactions, inventory visibility, customer balances and a plain-language transaction assistant into one workspace.

## What works

- **Overview:** current-month revenue, expenses, net result, outstanding customer balances, seven-day activity chart and contextual business insights.
- **Transactions:** create, search, review, delete and export records as CSV.
- **Inventory:** add products, adjust quantities and flag items at or below their reorder threshold.
- **Customers:** maintain a lightweight customer directory and outstanding balances.
- **Ask Ledgerly:** turn a plain-language note into a transaction draft. The user reviews and edits the draft before saving.
- **Currency display:** choose a currency symbol/code for the workspace display. This does not convert stored amounts or apply exchange rates.
- **Persistence:** SQLite database, initialized automatically with sample demo records on first run.

## Run locally

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000`.

## Deploy on Render

1. Push the contents of this folder to the root of a GitHub repository.
2. In Render, select **New → Web Service** and connect that repository.
3. Use:
   - Runtime: **Python**
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
   - Health check path: `/health`
4. Deploy.

A `render.yaml` Blueprint and `.env.example` are included. The app uses SQLite by default. On Render, the local filesystem of a service is ephemeral unless you configure persistent storage; attach a persistent disk on a plan that supports it and set `DATABASE_PATH` to a path on that disk (for example `/var/data/ledgerly.db`). Without persistent storage, demo changes may be lost after a redeploy or instance replacement.

## Optional real AI extraction

The transaction assistant works without an AI key using local parsing. To enable model-based extraction, configure an OpenAI-compatible API in Render's Environment settings:

| Variable | Example |
|---|---|
| `OPENAI_API_KEY` | Your provider API key |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` |
| `OPENAI_MODEL` | `gpt-4o-mini` |

Only the text entered into the transaction assistant is sent to the configured provider. If no key is set, or the provider is unavailable, the app falls back to local parsing. Never commit API keys to GitHub. Provider usage may incur charges; check the provider's current pricing and terms.

## Demo flow

1. Open Overview and explain the revenue, expense, net result and stock alert cards.
2. Add an income transaction.
3. Open **Ask Ledgerly**, enter: `Received 240 from a client for design work`.
4. Review and edit the suggested draft, then save it.
5. Open Inventory and increase/decrease an item's quantity.
6. Add a customer with an outstanding balance.
7. Export the transaction ledger as CSV.

## API

- `GET /api/summary`
- `GET|POST /api/transactions`
- `DELETE /api/transactions/<id>`
- `GET|POST /api/inventory`
- `PATCH|DELETE /api/inventory/<id>`
- `GET|POST /api/customers`
- `DELETE /api/customers/<id>`
- `POST /api/assistant`
- `GET /api/export`
- `GET /health`

## Important limitations

This is a hackathon MVP, not a production accounting platform. It does not include user accounts, role-based permissions, multi-tenant data separation, bank integrations, tax calculations, automated exchange rates, or audited financial reporting. The demo database contains fictional sample records. Do not enter sensitive or real customer financial data into the public demo. Before real-world use, add authentication, authorization, CSRF protection, rate limiting, audit logs, encrypted backups, monitoring and a reviewed data-retention policy.
