import os, re, csv, io, sqlite3, json
from datetime import date, datetime
from flask import Flask, render_template, request, jsonify, send_file, g

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-in-production")
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(os.path.dirname(__file__), "ledgerly.db"))

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def init_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
        description TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'General',
        amount REAL NOT NULL CHECK(amount > 0),
        transaction_date TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        sku TEXT DEFAULT '',
        quantity INTEGER NOT NULL DEFAULT 0,
        price REAL NOT NULL DEFAULT 0,
        reorder_level INTEGER NOT NULL DEFAULT 5,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT DEFAULT '',
        balance REAL NOT NULL DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    if count == 0:
        today = date.today()
        samples = [
            ("income","Website project","Services",1250,(today.replace(day=max(1,today.day-1))).isoformat()),
            ("expense","Workspace subscription","Software",29,(today.replace(day=max(1,today.day-2))).isoformat()),
            ("income","Product order #1042","Sales",485,(today.replace(day=max(1,today.day-3))).isoformat()),
            ("expense","Packaging supplies","Operations",86,(today.replace(day=max(1,today.day-4))).isoformat()),
            ("income","Consulting session","Services",320,(today.replace(day=max(1,today.day-5))).isoformat()),
            ("expense","Marketing campaign","Marketing",140,(today.replace(day=max(1,today.day-6))).isoformat()),
        ]
        conn.executemany("INSERT INTO transactions(kind,description,category,amount,transaction_date) VALUES(?,?,?,?,?)", samples)
        conn.executemany("INSERT INTO inventory(name,sku,quantity,price,reorder_level) VALUES(?,?,?,?,?)", [
            ("Studio notebook","ST-001",42,12.5,10),
            ("Wireless desk lamp","WD-014",8,34.0,10),
            ("Canvas tote bag","CT-008",23,18.0,8),
            ("Ceramic travel mug","CM-021",4,26.0,6),
        ])
        conn.executemany("INSERT INTO customers(name,email,balance) VALUES(?,?,?)", [
            ("Alex Morgan","alex@example.com",180),
            ("Taylor Reed","taylor@example.com",0),
            ("Jordan Lee","jordan@example.com",75),
        ])
    conn.commit()
    conn.close()

@app.route("/")
def index():
    return render_template("index.html")

@app.get("/api/summary")
def summary():
    conn = db()
    today = date.today()
    month_start = today.replace(day=1).isoformat()
    totals = conn.execute("""
      SELECT kind, COALESCE(SUM(amount),0) total FROM transactions
      WHERE transaction_date >= ? GROUP BY kind
    """, (month_start,)).fetchall()
    values = {r["kind"]: float(r["total"]) for r in totals}
    income, expenses = values.get("income",0), values.get("expense",0)
    low = conn.execute("SELECT COUNT(*) FROM inventory WHERE quantity <= reorder_level").fetchone()[0]
    outstanding = conn.execute("SELECT COALESCE(SUM(balance),0) FROM customers").fetchone()[0]
    recent = conn.execute("SELECT * FROM transactions ORDER BY transaction_date DESC,id DESC LIMIT 6").fetchall()
    return jsonify({
        "income":income,"expenses":expenses,"profit":income-expenses,
        "low_stock":low,"outstanding":float(outstanding),
        "recent":[dict(x) for x in recent],
        "monthly":[dict(x) for x in conn.execute("""
          SELECT transaction_date day,
          SUM(CASE WHEN kind='income' THEN amount ELSE 0 END) income,
          SUM(CASE WHEN kind='expense' THEN amount ELSE 0 END) expenses
          FROM transactions WHERE transaction_date >= date('now','-6 days')
          GROUP BY transaction_date ORDER BY transaction_date
        """).fetchall()]
    })

@app.route("/api/transactions", methods=["GET","POST"])
def transactions():
    conn = db()
    if request.method == "GET":
        rows = conn.execute("SELECT * FROM transactions ORDER BY transaction_date DESC,id DESC").fetchall()
        return jsonify([dict(r) for r in rows])
    data = request.get_json(force=True)
    kind = data.get("kind")
    desc = (data.get("description") or "").strip()
    category = (data.get("category") or "General").strip()
    try: amount = float(data.get("amount",0))
    except (TypeError,ValueError): amount = 0
    tx_date = data.get("transaction_date") or date.today().isoformat()
    if kind not in ("income","expense") or not desc or amount <= 0:
        return jsonify({"error":"Enter a description, a valid type, and an amount greater than zero."}),400
    conn.execute("INSERT INTO transactions(kind,description,category,amount,transaction_date) VALUES(?,?,?,?,?)",
                 (kind,desc,category,amount,tx_date))
    conn.commit()
    return jsonify({"ok":True})

@app.delete("/api/transactions/<int:item_id>")
def delete_transaction(item_id):
    db().execute("DELETE FROM transactions WHERE id=?",(item_id,))
    db().commit()
    return jsonify({"ok":True})

@app.route("/api/inventory", methods=["GET","POST"])
def inventory():
    conn = db()
    if request.method == "GET":
        return jsonify([dict(r) for r in conn.execute("SELECT * FROM inventory ORDER BY name").fetchall()])
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    if not name: return jsonify({"error":"Item name is required."}),400
    try:
        qty=int(data.get("quantity",0)); price=float(data.get("price",0)); reorder=int(data.get("reorder_level",5))
    except (TypeError,ValueError):
        return jsonify({"error":"Quantity, price and reorder level must be valid numbers."}),400
    if qty < 0 or price < 0 or reorder < 0: return jsonify({"error":"Values cannot be negative."}),400
    conn.execute("INSERT INTO inventory(name,sku,quantity,price,reorder_level) VALUES(?,?,?,?,?)",
                 (name,(data.get("sku") or "").strip(),qty,price,reorder))
    conn.commit()
    return jsonify({"ok":True})

@app.patch("/api/inventory/<int:item_id>")
def update_inventory(item_id):
    data=request.get_json(force=True)
    try: qty=int(data.get("quantity"))
    except (TypeError,ValueError): return jsonify({"error":"Enter a valid quantity."}),400
    if qty < 0: return jsonify({"error":"Quantity cannot be negative."}),400
    db().execute("UPDATE inventory SET quantity=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(qty,item_id))
    db().commit()
    return jsonify({"ok":True})

@app.delete("/api/inventory/<int:item_id>")
def delete_inventory(item_id):
    db().execute("DELETE FROM inventory WHERE id=?",(item_id,))
    db().commit()
    return jsonify({"ok":True})

@app.route("/api/customers", methods=["GET","POST"])
def customers():
    conn=db()
    if request.method=="GET":
        return jsonify([dict(r) for r in conn.execute("SELECT * FROM customers ORDER BY name").fetchall()])
    data=request.get_json(force=True)
    name=(data.get("name") or "").strip()
    if not name: return jsonify({"error":"Customer name is required."}),400
    try: balance=float(data.get("balance",0))
    except (TypeError,ValueError): return jsonify({"error":"Enter a valid balance."}),400
    conn.execute("INSERT INTO customers(name,email,balance) VALUES(?,?,?)",(name,(data.get("email") or "").strip(),balance))
    conn.commit()
    return jsonify({"ok":True})

@app.delete("/api/customers/<int:item_id>")
def delete_customer(item_id):
    db().execute("DELETE FROM customers WHERE id=?",(item_id,))
    db().commit()
    return jsonify({"ok":True})


def ai_transaction_parse(message):
    """Optional OpenAI-compatible extraction. Only the user's message is sent."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    import urllib.request
    endpoint = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": (
                "Extract a single business transaction from the user's text. "
                "Return JSON only with keys kind, description, category, amount. "
                "kind must be income or expense. amount must be a positive number. "
                "If no amount or transaction direction is clear, use null for amount or kind. "
                "Never invent missing details. Keep description concise. "
                "Choose a concise category such as Sales, Services, Software, Operations, Marketing, Travel, or General."
            )},
            {"role": "user", "content": message[:1200]}
        ]
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=12) as response:
        result = json.loads(response.read().decode("utf-8"))
    content = result["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    kind = parsed.get("kind")
    try:
        amount = float(parsed.get("amount"))
    except (TypeError, ValueError):
        return None
    if kind not in ("income", "expense") or amount <= 0:
        return None
    return {
        "kind": kind,
        "description": str(parsed.get("description") or "Quick entry")[:70],
        "category": str(parsed.get("category") or "General")[:35],
        "amount": amount,
        "transaction_date": date.today().isoformat()
    }

@app.post("/api/assistant")
def assistant():
    text=(request.get_json(force=True).get("message") or "").strip()
    if not text:
        return jsonify({"error":"Write a transaction to get started."}),400

    # Prefer a configured AI model; safely fall back to local parsing if unavailable.
    if os.environ.get("OPENAI_API_KEY"):
        try:
            parsed = ai_transaction_parse(text)
            if parsed:
                return jsonify({
                    "reply": f"AI prepared a {parsed['kind']} draft for {parsed['amount']:,.2f}. Review every field before saving.",
                    "parsed": parsed,
                    "mode": "ai"
                })
        except Exception:
            app.logger.exception("Optional AI transaction extraction failed; using local parser.")

    amount_match=re.search(r'(?<!\w)(\d+(?:[.,]\d{1,2})?)(?!\w)',text)
    if not amount_match:
        return jsonify({"reply":"I couldn't identify an amount. Try: “Received 240 from a client for design work.”","parsed":None,"mode":"local"})
    amount=float(amount_match.group(1).replace(",",""))
    low=text.lower()
    expense_words=["spent","paid","bought","purchase","expense","cost","ordered","purchased","charged"]
    income_words=["received","earned","sold","sale","payment","invoice paid"]
    kind="expense" if any(w in low for w in expense_words) else "income"
    if any(w in low for w in income_words):
        kind="income"
    category="General"
    for terms, label in [
        (["client","design","consult","project","service"],"Services"),
        (["software","subscription","hosting","domain","saas"],"Software"),
        (["packaging","shipping","supplies","stock"],"Operations"),
        (["marketing","advert","campaign"],"Marketing"),
        (["product","order","sale","sold"],"Sales"),
        (["travel","taxi","flight","hotel"],"Travel")
    ]:
        if any(term in low for term in terms):
            category=label
            break
    cleaned=re.sub(r'\b(received|earned|income|spent|paid|bought|purchase|purchased|expense|cost|ordered|sold|sale|payment|invoice paid|for|from|on|today)\b','',text,flags=re.I)
    cleaned=re.sub(r'[$€£¥]\s*\d+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?\s*(?:usd|eur|gbp|cad|aud)', '', cleaned, flags=re.I)
    cleaned=re.sub(r'\b\d+(?:[.,]\d{1,2})?\b','',cleaned)
    desc=re.sub(r'\s+',' ',cleaned).strip(" ,.-") or "Quick entry"
    return jsonify({
        "reply":f"I prepared a {kind} draft for {amount:,.2f}. Review the details before saving.",
        "parsed":{"kind":kind,"description":desc[:70],"category":category,"amount":amount,"transaction_date":date.today().isoformat()},
        "mode":"local"
    })

@app.get("/api/export")
def export():
    rows=db().execute("SELECT transaction_date,kind,description,category,amount FROM transactions ORDER BY transaction_date DESC").fetchall()
    output=io.StringIO()
    writer=csv.writer(output)
    writer.writerow(["Date","Type","Description","Category","Amount"])
    for r in rows: writer.writerow([r["transaction_date"],r["kind"],r["description"],r["category"],r["amount"]])
    mem=io.BytesIO(output.getvalue().encode("utf-8-sig"))
    return send_file(mem,mimetype="text/csv",as_attachment=True,download_name="ledgerly-transactions.csv")

@app.get("/health")
def health():
    return {"status":"ok"}

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),debug=False)
