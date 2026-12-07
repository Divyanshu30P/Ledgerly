# Ledgerly — Hackathon submission brief

## One-line pitch
Ledgerly gives independent business owners one clear workspace to understand their cash flow, track stock, manage customer balances and turn everyday notes into reviewable transaction records.

## The problem
Independent businesses often spread basic operations across notebooks, spreadsheets and disconnected tools. This makes it harder to spot costs, know what needs restocking, and keep track of customer balances.

## The solution
Ledgerly combines a lightweight financial overview, transaction ledger, inventory tracker and customer directory. Its natural-language assistant turns a plain-language note into a suggested transaction, with a human review step before anything is saved.

## What makes the experience useful
- **One operational picture:** revenue, expenses, net result, receivables and stock alerts are visible together.
- **Low-friction capture:** describe a transaction in ordinary language instead of filling every field manually.
- **Human approval:** the assistant proposes a draft; the owner can inspect and edit it before saving.
- **Actionable inventory:** low-stock products are flagged and quantities can be adjusted directly.
- **Portable records:** transaction history can be exported as CSV.

## Suggested live demo (90 seconds)
1. Start on Overview. Explain that the dashboard combines money movement, receivables and inventory attention signals.
2. Add an income record for a completed client project.
3. Open Ask Ledgerly and enter: `Received 240 from a client for design work`.
4. Show the extracted type, description and amount. Edit the draft if needed, then save.
5. Open Inventory. Adjust a low-stock product quantity and show the status update.
6. Add a customer with an outstanding balance.
7. Return to Overview and show the refreshed metrics. Mention CSV export.

## Technology
- Python + Flask REST endpoints
- SQLite persistence
- HTML, CSS and vanilla JavaScript
- Responsive dashboard and Canvas-based activity chart
- Optional OpenAI-compatible language-model extraction via environment variables; local parsing fallback when no provider is configured

## Honest scope
Ledgerly is a hackathon MVP. It does not currently provide user authentication, multi-tenant isolation, bank integrations, tax calculations, live exchange rates or audited financial reporting. The currency selector changes the displayed currency label; it does not convert amounts. The included sample data is fictional. Do not use the public demo for real financial or customer records.

## Short pitch
"Small business owners don't need another complicated system. Ledgerly brings the essentials into one calm, practical workspace: what came in, what went out, what's in stock and who still owes. Its assistant turns everyday language into a transaction draft, while keeping the owner in control of the final entry. The result is less admin friction and a clearer view of the business."
