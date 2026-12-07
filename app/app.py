import json
import os
from datetime import date
from decimal import Decimal, InvalidOperation

import boto3
import pymysql
from flask import Flask, redirect, render_template_string, request

app = Flask(__name__)
_creds = None
CATEGORIES = ["Food", "Transport", "Bills", "Shopping", "Other"]


def get_creds():
    global _creds
    if _creds is None:
        region = (
            os.environ.get("AWS_REGION")
            or os.environ.get("AWS_DEFAULT_REGION", "ap-south-1")
        )
        client = boto3.client("secretsmanager", region_name=region)
        resp = client.get_secret_value(SecretId=os.environ["SECRET_ARN"])
        _creds = json.loads(resp["SecretString"])
    return _creds


def get_conn():
    c = get_creds()
    return pymysql.connect(
        host=c["host"],
        port=int(c.get("port", 3306)),
        user=c["username"],
        password=c["password"],
        database=c["dbname"],
        connect_timeout=5,
        read_timeout=10,
        write_timeout=10,
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
    )
def init_db():
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    description VARCHAR(255) NOT NULL,
                    amount DECIMAL(10,2) NOT NULL,
                    category VARCHAR(100),
                    spent_on DATE NOT NULL
                )
            """)
        conn.close()
    except Exception as e:
        app.logger.error("init_db failed: %s", e)


init_db()

PAGE = """
<!doctype html>
<title>Expense Tracker</title>
<style>
  body { font-family: sans-serif; max-width: 720px; margin: 2rem auto; padding: 0 1rem; }
  form.add { display: grid; gap: .5rem; grid-template-columns: 2fr 1fr 1fr 1fr auto; }
  input, select, button { padding: .5rem; }
  table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
  td, th { border-bottom: 1px solid #ddd; padding: .4rem; text-align: left; }
  .total { font-size: 1.2rem; margin-top: 1rem; }
</style>
<h1>Expense Tracker</h1>
<form class="add" method="post" action="/add">
  <input name="description" placeholder="What for?" required maxlength="255">
  <input name="amount" type="number" step="0.01" min="0.01" placeholder="Amount" required>
  <select name="category">
    {% for c in categories %}<option>{{ c }}</option>{% endfor %}
  </select>
  <input name="spent_on" type="date" value="{{ today }}" required>
  <button type="submit">Add</button>
</form>

<p class="total"><b>Total spent: {{ "%.2f"|format(grand) }}</b></p>
<ul>
  {% for t in totals %}<li>{{ t.category }}: {{ "%.2f"|format(t.total) }}</li>{% endfor %}
</ul>

<table>
  <tr><th>Date</th><th>Description</th><th>Category</th><th>Amount</th><th></th></tr>
  {% for r in rows %}
  <tr>
    <td>{{ r.spent_on }}</td>
    <td>{{ r.description }}</td>
    <td>{{ r.category }}</td>
    <td>{{ "%.2f"|format(r.amount) }}</td>
    <td>
      <form method="post" action="/delete/{{ r.id }}">
        <button type="submit">Delete</button>
      </form>
    </td>
  </tr>
  {% endfor %}
</table>
"""


@app.route("/health")
def health():
    return {"status": "ok"}, 200


@app.route("/")
def index():
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, description, amount, category, spent_on "
                "FROM expenses ORDER BY spent_on DESC, id DESC LIMIT 50"
            )
            rows = cur.fetchall()
            cur.execute(
                "SELECT category, SUM(amount) AS total FROM expenses "
                "GROUP BY category ORDER BY total DESC"
            )
            totals = cur.fetchall()
        grand = sum((t["total"] for t in totals), Decimal("0.00"))
        return render_template_string(
            PAGE,
            rows=rows,
            totals=totals,
            grand=grand,
            categories=CATEGORIES,
            today=date.today().isoformat(),
        )
    except Exception as e:
        app.logger.exception("DB error: %s", e)
        return "Database error", 500
    finally:
        if conn is not None:
            conn.close()


@app.route("/add", methods=["POST"])
def add():
    try:
        description = request.form["description"].strip()[:255]
        amount = Decimal(request.form["amount"])
        category = request.form["category"]
        spent_on = date.fromisoformat(request.form["spent_on"])
        if not amount.is_finite() or not description or amount <= 0 or category not in CATEGORIES:
            return "Invalid input", 400
    except (InvalidOperation, ValueError, KeyError):
        return "Invalid input", 400

    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO expenses (description, amount, category, spent_on) "
                "VALUES (%s, %s, %s, %s)",
                (description, amount, category, spent_on),
            )
        return redirect("/")
    except Exception as e:
        app.logger.exception("DB error: %s", e)
        return "Database error", 500
    finally:
        if conn is not None:
            conn.close()


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("DELETE FROM expenses WHERE id = %s", (expense_id,))
        return redirect("/")
    except Exception as e:
        app.logger.exception("DB error: %s", e)
        return "Database error", 500
    finally:
        if conn is not None:
            conn.close()