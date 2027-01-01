import argparse
import csv
import io
import json
import os
import sqlite3
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

DEFAULT_PORT = 3136
HOST = "127.0.0.1"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "budget.db")

LOCK = threading.RLock()


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with LOCK:
        conn = get_conn()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    month TEXT NOT NULL,
                    category_id INTEGER NOT NULL,
                    amount_cents INTEGER NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(month, category_id),
                    FOREIGN KEY(category_id) REFERENCES categories(id)
                );
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    month TEXT NOT NULL,
                    category_id INTEGER NOT NULL,
                    amount_cents INTEGER NOT NULL,
                    note TEXT NOT NULL DEFAULT '',
                    expense_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'draft',
                    created_at TEXT NOT NULL,
                    posted_at TEXT,
                    voided_at TEXT,
                    void_reason TEXT,
                    FOREIGN KEY(category_id) REFERENCES categories(id)
                );
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    expense_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    detail TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                """
            )
            conn.commit()
        finally:
            conn.close()


def row_to_dict(row):
    return {k: row[k] for k in row.keys()}


def parse_month(value):
    if not isinstance(value, str) or len(value) != 7 or value[4] != "-":
        return None
    try:
        y = int(value[:4])
        m = int(value[5:7])
    except ValueError:
        return None
    if y < 1970 or y > 9999 or m < 1 or m > 12:
        return None
    return value


def parse_amount(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float):
        if value != int(value):
            return None
        return int(value) if value >= 0 else None
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        try:
            n = int(s)
        except ValueError:
            return None
        return n if n >= 0 else None
    return None


def parse_date(value):
    if not isinstance(value, str):
        return None
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None
    return value


def get_category(conn, category_id):
    row = conn.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    return row_to_dict(row) if row else None


def get_expense(conn, expense_id):
    row = conn.execute(
        """SELECT e.*, c.name AS category_name
           FROM expenses e JOIN categories c ON c.id = e.category_id
           WHERE e.id = ?""",
        (expense_id,),
    ).fetchone()
    return row_to_dict(row) if row else None


def add_audit(conn, expense_id, action, detail=""):
    conn.execute(
        "INSERT INTO audit_logs (expense_id, action, detail, created_at) VALUES (?, ?, ?, ?)",
        (expense_id, action, detail, now_str()),
    )


def build_report(conn, month):
    cats = [row_to_dict(r) for r in conn.execute("SELECT * FROM categories ORDER BY id")]
    budgets = {
        r["category_id"]: r["amount_cents"]
        for r in conn.execute("SELECT category_id, amount_cents FROM budgets WHERE month = ?", (month,))
    }
    posted = {
        r["category_id"]: r["total"]
        for r in conn.execute(
            "SELECT category_id, SUM(amount_cents) AS total FROM expenses "
            "WHERE month = ? AND status = 'posted' GROUP BY category_id",
            (month,),
        )
    }
    draft = {
        r["category_id"]: r["total"]
        for r in conn.execute(
            "SELECT category_id, SUM(amount_cents) AS total FROM expenses "
            "WHERE month = ? AND status = 'draft' GROUP BY category_id",
            (month,),
        )
    }
    voided = {
        r["category_id"]: r["total"]
        for r in conn.execute(
            "SELECT category_id, SUM(amount_cents) AS total FROM expenses "
            "WHERE month = ? AND status = 'voided' GROUP BY category_id",
            (month,),
        )
    }
    draft_count = conn.execute(
        "SELECT COUNT(*) AS c FROM expenses WHERE month = ? AND status = 'draft'", (month,)
    ).fetchone()["c"]

    items = []
    total_budget = 0
    total_posted = 0
    total_draft = 0
    total_voided = 0
    warnings = []
    for c in cats:
        cid = c["id"]
        b = budgets.get(cid)
        p = posted.get(cid, 0)
        d = draft.get(cid, 0)
        v = voided.get(cid, 0)
        total_budget += b or 0
        total_posted += p
        total_draft += d
        total_voided += v
        over_posted = b is not None and p > b
        over_expected = b is not None and (p + d) > b
        if over_posted:
            warnings.append(
                {
                    "category_id": cid,
                    "category_name": c["name"],
                    "type": "posted_over",
                    "budget_cents": b,
                    "posted_cents": p,
                    "over_cents": p - b,
                }
            )
        elif over_expected:
            warnings.append(
                {
                    "category_id": cid,
                    "category_name": c["name"],
                    "type": "expected_over",
                    "budget_cents": b,
                    "posted_cents": p,
                    "draft_cents": d,
                    "expected_cents": p + d,
                    "over_cents": p + d - b,
                }
            )
        items.append(
            {
                "category_id": cid,
                "category_name": c["name"],
                "budget_cents": b,
                "posted_cents": p,
                "draft_cents": d,
                "voided_cents": v,
                "expected_cents": p + d,
                "over_posted": over_posted,
                "over_expected": over_expected,
            }
        )

    return {
        "month": month,
        "has_budget": len(budgets) > 0,
        "draft_count": draft_count,
        "total_budget_cents": total_budget,
        "total_posted_cents": total_posted,
        "total_draft_cents": total_draft,
        "total_voided_cents": total_voided,
        "total_expected_cents": total_posted + total_draft,
        "items": items,
        "warnings": warnings,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "BudgetServer/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, code, message):
        self._send_json(code, {"error": message})

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return None
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None
        return data if isinstance(data, dict) else None

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/" or path == "/index.html":
                return self._serve_index()
            if path == "/api/config":
                return self._send_json(200, {"port": DEFAULT_PORT, "currency": "CNY", "unit": "cent"})
            if path == "/api/categories":
                return self._list_categories()
            if path == "/api/budgets":
                return self._list_budgets(query)
            if path == "/api/expenses":
                return self._list_expenses(query)
            if path == "/api/report":
                return self._get_report(query)
            if path == "/api/export.csv":
                return self._export_csv(query)
            if path.startswith("/api/expenses/") and path.endswith("/audit"):
                eid = self._parse_id(path.split("/")[3])
                if eid is None:
                    return self._error(400, "无效的记录ID")
                return self._expense_audit(eid)
            if path.startswith("/api/expenses/"):
                eid = self._parse_id(path.split("/")[3])
                if eid is None:
                    return self._error(400, "无效的记录ID")
                return self._get_expense(eid)
            return self._error(404, "接口不存在")
        except Exception as exc:
            return self._error(500, "服务器内部错误: %s" % exc)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path == "/api/categories":
                return self._create_category()
            if path == "/api/budgets":
                return self._upsert_budget()
            if path == "/api/expenses":
                return self._create_expense()
            if path.startswith("/api/expenses/") and path.endswith("/post"):
                eid = self._parse_id(path.split("/")[3])
                if eid is None:
                    return self._error(400, "无效的记录ID")
                return self._post_expense(eid)
            if path.startswith("/api/expenses/") and path.endswith("/void"):
                eid = self._parse_id(path.split("/")[3])
                if eid is None:
                    return self._error(400, "无效的记录ID")
                return self._void_expense(eid)
            return self._error(404, "接口不存在")
        except Exception as exc:
            return self._error(500, "服务器内部错误: %s" % exc)

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/api/expenses/"):
                eid = self._parse_id(path.split("/")[3])
                if eid is None:
                    return self._error(400, "无效的记录ID")
                return self._update_expense(eid)
            return self._error(404, "接口不存在")
        except Exception as exc:
            return self._error(500, "服务器内部错误: %s" % exc)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/api/categories/"):
                cid = self._parse_id(path.split("/")[3])
                if cid is None:
                    return self._error(400, "无效的分类ID")
                return self._delete_category(cid)
            if path.startswith("/api/budgets/"):
                bid = self._parse_id(path.split("/")[3])
                if bid is None:
                    return self._error(400, "无效的预算ID")
                return self._delete_budget(bid)
            return self._error(404, "接口不存在")
        except Exception as exc:
            return self._error(500, "服务器内部错误: %s" % exc)

    @staticmethod
    def _parse_id(value):
        try:
            n = int(value)
        except (TypeError, ValueError):
            return None
        return n if n > 0 else None

    def _serve_index(self):
        index_path = os.path.join(BASE_DIR, "index.html")
        if not os.path.isfile(index_path):
            return self._error(404, "index.html 不存在")
        with open(index_path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _list_categories(self):
        with LOCK:
            conn = get_conn()
            try:
                rows = [row_to_dict(r) for r in conn.execute("SELECT * FROM categories ORDER BY id")]
            finally:
                conn.close()
        self._send_json(200, {"items": rows})

    def _create_category(self):
        data = self._read_json()
        if data is None:
            return self._error(400, "请求体必须是 JSON 对象")
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            return self._error(400, "分类名称必填")
        name = name.strip()
        with LOCK:
            conn = get_conn()
            try:
                exists = conn.execute("SELECT id FROM categories WHERE name = ?", (name,)).fetchone()
                if exists:
                    return self._error(400, "分类名称已存在")
                cur = conn.execute(
                    "INSERT INTO categories (name, created_at) VALUES (?, ?)", (name, now_str())
                )
                conn.commit()
                row = conn.execute("SELECT * FROM categories WHERE id = ?", (cur.lastrowid,)).fetchone()
            finally:
                conn.close()
        self._send_json(201, row_to_dict(row))

    def _delete_category(self, cid):
        with LOCK:
            conn = get_conn()
            try:
                cat = get_category(conn, cid)
                if not cat:
                    return self._error(404, "分类不存在")
                used = conn.execute(
                    "SELECT COUNT(*) AS c FROM expenses WHERE category_id = ?", (cid,)
                ).fetchone()["c"]
                if used:
                    return self._error(400, "该分类下存在支出记录，无法删除")
                conn.execute("DELETE FROM budgets WHERE category_id = ?", (cid,))
                conn.execute("DELETE FROM categories WHERE id = ?", (cid,))
                conn.commit()
            finally:
                conn.close()
        self._send_json(200, {"deleted": True, "id": cid})

    def _list_budgets(self, query):
        month = query.get("month", [None])[0]
        with LOCK:
            conn = get_conn()
            try:
                if month is not None:
                    if parse_month(month) is None:
                        return self._error(400, "月份格式应为 YYYY-MM")
                    rows = conn.execute(
                        """SELECT b.*, c.name AS category_name FROM budgets b
                           JOIN categories c ON c.id = b.category_id
                           WHERE b.month = ? ORDER BY b.category_id""",
                        (month,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """SELECT b.*, c.name AS category_name FROM budgets b
                           JOIN categories c ON c.id = b.category_id
                           ORDER BY b.month, b.category_id"""
                    ).fetchall()
            finally:
                conn.close()
        self._send_json(200, {"items": [row_to_dict(r) for r in rows]})

    def _upsert_budget(self):
        data = self._read_json()
        if data is None:
            return self._error(400, "请求体必须是 JSON 对象")
        month = parse_month(data.get("month"))
        if month is None:
            return self._error(400, "月份必填且格式应为 YYYY-MM")
        cid = self._parse_id(data.get("category_id"))
        if cid is None:
            return self._error(400, "分类ID必填且必须为正整数")
        amount = parse_amount(data.get("amount_cents"))
        if amount is None:
            return self._error(400, "预算金额必填且必须为非负整数分")
        with LOCK:
            conn = get_conn()
            try:
                if not get_category(conn, cid):
                    return self._error(404, "分类不存在")
                existing = conn.execute(
                    "SELECT id FROM budgets WHERE month = ? AND category_id = ?", (month, cid)
                ).fetchone()
                if existing:
                    conn.execute(
                        "UPDATE budgets SET amount_cents = ?, updated_at = ? WHERE id = ?",
                        (amount, now_str(), existing["id"]),
                    )
                    bid = existing["id"]
                    created = False
                else:
                    cur = conn.execute(
                        "INSERT INTO budgets (month, category_id, amount_cents, updated_at) VALUES (?, ?, ?, ?)",
                        (month, cid, amount, now_str()),
                    )
                    bid = cur.lastrowid
                    created = True
                conn.commit()
                row = conn.execute(
                    """SELECT b.*, c.name AS category_name FROM budgets b
                       JOIN categories c ON c.id = b.category_id WHERE b.id = ?""",
                    (bid,),
                ).fetchone()
            finally:
                conn.close()
        self._send_json(201 if created else 200, row_to_dict(row))

    def _delete_budget(self, bid):
        with LOCK:
            conn = get_conn()
            try:
                row = conn.execute("SELECT * FROM budgets WHERE id = ?", (bid,)).fetchone()
                if not row:
                    return self._error(404, "预算不存在")
                conn.execute("DELETE FROM budgets WHERE id = ?", (bid,))
                conn.commit()
            finally:
                conn.close()
        self._send_json(200, {"deleted": True, "id": bid})

    def _list_expenses(self, query):
        month = query.get("month", [None])[0]
        status = query.get("status", [None])[0]
        cid = query.get("category_id", [None])[0]
        sql = (
            "SELECT e.*, c.name AS category_name FROM expenses e "
            "JOIN categories c ON c.id = e.category_id WHERE 1=1"
        )
        params = []
        if month is not None:
            if parse_month(month) is None:
                return self._error(400, "月份格式应为 YYYY-MM")
            sql += " AND e.month = ?"
            params.append(month)
        if status is not None:
            if status not in ("draft", "posted", "voided"):
                return self._error(400, "状态只能是 draft、posted 或 voided")
            sql += " AND e.status = ?"
            params.append(status)
        if cid is not None:
            cid_int = self._parse_id(cid)
            if cid_int is None:
                return self._error(400, "分类ID无效")
            sql += " AND e.category_id = ?"
            params.append(cid_int)
        sql += " ORDER BY e.expense_date DESC, e.id DESC"
        with LOCK:
            conn = get_conn()
            try:
                rows = [row_to_dict(r) for r in conn.execute(sql, params)]
            finally:
                conn.close()
        self._send_json(200, {"items": rows})

    def _get_expense(self, eid):
        with LOCK:
            conn = get_conn()
            try:
                exp = get_expense(conn, eid)
            finally:
                conn.close()
        if not exp:
            return self._error(404, "支出记录不存在")
        self._send_json(200, exp)

    def _expense_audit(self, eid):
        with LOCK:
            conn = get_conn()
            try:
                if not get_expense(conn, eid):
                    return self._error(404, "支出记录不存在")
                rows = [
                    row_to_dict(r)
                    for r in conn.execute(
                        "SELECT * FROM audit_logs WHERE expense_id = ? ORDER BY id", (eid,)
                    )
                ]
            finally:
                conn.close()
        self._send_json(200, {"items": rows})

    def _create_expense(self):
        data = self._read_json()
        if data is None:
            return self._error(400, "请求体必须是 JSON 对象")
        cid = self._parse_id(data.get("category_id"))
        if cid is None:
            return self._error(400, "分类ID必填且必须为正整数")
        amount = parse_amount(data.get("amount_cents"))
        if amount is None or amount <= 0:
            return self._error(400, "支出金额必填且必须为正整数分")
        expense_date = parse_date(data.get("expense_date"))
        if expense_date is None:
            return self._error(400, "支出日期必填且格式应为 YYYY-MM-DD")
        month = expense_date[:7]
        note = data.get("note", "")
        if note is None:
            note = ""
        if not isinstance(note, str):
            return self._error(400, "备注必须是字符串")
        with LOCK:
            conn = get_conn()
            try:
                if not get_category(conn, cid):
                    return self._error(404, "分类不存在")
                cur = conn.execute(
                    """INSERT INTO expenses
                       (month, category_id, amount_cents, note, expense_date, status, created_at)
                       VALUES (?, ?, ?, ?, ?, 'draft', ?)""",
                    (month, cid, amount, note.strip(), expense_date, now_str()),
                )
                eid = cur.lastrowid
                add_audit(conn, eid, "create", "创建草稿")
                conn.commit()
                exp = get_expense(conn, eid)
            finally:
                conn.close()
        self._send_json(201, exp)

    def _update_expense(self, eid):
        data = self._read_json()
        if data is None:
            return self._error(400, "请求体必须是 JSON 对象")
        with LOCK:
            conn = get_conn()
            try:
                exp = get_expense(conn, eid)
                if not exp:
                    return self._error(404, "支出记录不存在")
                if exp["status"] != "draft":
                    return self._error(400, "仅草稿状态的记录可以修改")
                cid = exp["category_id"]
                if "category_id" in data:
                    cid = self._parse_id(data.get("category_id"))
                    if cid is None:
                        return self._error(400, "分类ID必须为正整数")
                    if not get_category(conn, cid):
                        return self._error(404, "分类不存在")
                amount = exp["amount_cents"]
                if "amount_cents" in data:
                    amount = parse_amount(data.get("amount_cents"))
                    if amount is None or amount <= 0:
                        return self._error(400, "支出金额必须为正整数分")
                expense_date = exp["expense_date"]
                if "expense_date" in data:
                    expense_date = parse_date(data.get("expense_date"))
                    if expense_date is None:
                        return self._error(400, "支出日期格式应为 YYYY-MM-DD")
                note = exp["note"]
                if "note" in data:
                    note = data.get("note") or ""
                    if not isinstance(note, str):
                        return self._error(400, "备注必须是字符串")
                    note = note.strip()
                conn.execute(
                    """UPDATE expenses SET category_id = ?, amount_cents = ?, note = ?,
                       expense_date = ?, month = ? WHERE id = ?""",
                    (cid, amount, note, expense_date, expense_date[:7], eid),
                )
                add_audit(conn, eid, "update", "修改草稿")
                conn.commit()
                exp = get_expense(conn, eid)
            finally:
                conn.close()
        self._send_json(200, exp)

    def _post_expense(self, eid):
        with LOCK:
            conn = get_conn()
            try:
                exp = get_expense(conn, eid)
                if not exp:
                    return self._error(404, "支出记录不存在")
                if exp["status"] == "posted":
                    return self._error(400, "该记录已入账，不能重复复核")
                if exp["status"] == "voided":
                    return self._error(400, "该记录已作废，不能复核入账")
                if exp["status"] != "draft":
                    return self._error(400, "仅草稿状态的记录可以复核入账")
                conn.execute(
                    "UPDATE expenses SET status = 'posted', posted_at = ? WHERE id = ?",
                    (now_str(), eid),
                )
                add_audit(conn, eid, "post", "复核入账")
                conn.commit()
                exp = get_expense(conn, eid)
            finally:
                conn.close()
        self._send_json(200, exp)

    def _void_expense(self, eid):
        data = self._read_json()
        if data is None:
            return self._error(400, "请求体必须是 JSON 对象")
        reason = data.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            return self._error(400, "作废原因必填")
        reason = reason.strip()
        with LOCK:
            conn = get_conn()
            try:
                exp = get_expense(conn, eid)
                if not exp:
                    return self._error(404, "支出记录不存在")
                if exp["status"] == "voided":
                    return self._error(400, "该记录已作废，作废为终态不可恢复")
                if exp["status"] == "draft":
                    return self._error(400, "草稿不可作废，仅已入账记录可作废")
                if exp["status"] != "posted":
                    return self._error(400, "仅已入账记录可作废")
                conn.execute(
                    "UPDATE expenses SET status = 'voided', voided_at = ?, void_reason = ? WHERE id = ?",
                    (now_str(), reason, eid),
                )
                add_audit(conn, eid, "void", "作废原因: " + reason)
                conn.commit()
                exp = get_expense(conn, eid)
            finally:
                conn.close()
        self._send_json(200, exp)

    def _get_report(self, query):
        month = query.get("month", [None])[0]
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        if parse_month(month) is None:
            return self._error(400, "月份格式应为 YYYY-MM")
        with LOCK:
            conn = get_conn()
            try:
                report = build_report(conn, month)
            finally:
                conn.close()
        self._send_json(200, report)

    def _export_csv(self, query):
        month = query.get("month", [None])[0]
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        if parse_month(month) is None:
            return self._error(400, "月份格式应为 YYYY-MM")
        with LOCK:
            conn = get_conn()
            try:
                rows = conn.execute(
                    """SELECT e.id, e.expense_date, c.name AS category_name, e.amount_cents,
                              e.note, e.posted_at
                       FROM expenses e JOIN categories c ON c.id = e.category_id
                       WHERE e.month = ? AND e.status = 'posted'
                       ORDER BY e.expense_date, e.id""",
                    (month,),
                ).fetchall()
            finally:
                conn.close()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["id", "expense_date", "category", "amount_cents", "note", "posted_at"])
        for r in rows:
            writer.writerow(
                [r["id"], r["expense_date"], r["category_name"], r["amount_cents"], r["note"], r["posted_at"]]
            )
        body = buf.getvalue().encode("utf-8-sig")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", 'attachment; filename="expenses-%s.csv"' % month)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description="个人预算记账系统后端")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="监听端口，默认 %d" % DEFAULT_PORT)
    args = parser.parse_args()
    init_db()
    server = ThreadingHTTPServer((HOST, args.port), Handler)
    print("Budget server listening on http://%s:%d" % (HOST, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# --- P6 兼容层：允许以 file:// 直接打开前端时跨域访问本服务 ---
def _p6_enable_cors():
    import http.server as _p6_http

    handler_cls = None
    for _p6_value in list(globals().values()):
        if (isinstance(_p6_value, type)
                and issubclass(_p6_value, _p6_http.BaseHTTPRequestHandler)
                and _p6_value is not _p6_http.BaseHTTPRequestHandler):
            handler_cls = _p6_value
            break
    if handler_cls is None or getattr(handler_cls, "_p6_cors_ready", False):
        return

    def _p6_do_options(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    _p6_original_send_header = handler_cls.send_header

    def _p6_send_header(self, keyword, value):
        if str(keyword).lower() == "content-type":
            _p6_original_send_header(self, "Access-Control-Allow-Origin", "*")
        _p6_original_send_header(self, keyword, value)

    handler_cls.do_OPTIONS = _p6_do_options
    handler_cls.send_header = _p6_send_header
    handler_cls._p6_cors_ready = True


_p6_enable_cors()

# --- P6 兼容层：端口被占用时自动顺延，并记录实际监听地址 ---
def _p6_enable_auto_port():
    import json as _p6_json
    import os as _p6_os
    import socket as _p6_socket

    _p6_base = globals().get("ThreadingHTTPServer")
    if _p6_base is None or getattr(_p6_base, "_p6_auto_port_v2", False):
        return

    def _p6_port_busy(host, port):
        probe = "127.0.0.1" if host in ("", "0.0.0.0", "::") else host
        try:
            with _p6_socket.create_connection((probe, port), timeout=0.3):
                return True
        except OSError:
            return False

    class _p6AutoPortServer(_p6_base):
        _p6_auto_port_v2 = True

        def __init__(self, server_address, handler_cls, bind_and_activate=True):
            host = server_address[0]
            port = server_address[1]
            last_error = None
            for _ in range(50):
                if _p6_port_busy(host, port):
                    port += 1
                    continue
                try:
                    super().__init__((host, port), handler_cls, bind_and_activate)
                    break
                except OSError as error:
                    last_error = error
                    try:
                        self.socket.close()
                    except OSError:
                        pass
                    port += 1
            else:
                raise last_error
            actual = self.server_address[1]
            try:
                runtime_path = _p6_os.path.join(
                    _p6_os.path.dirname(_p6_os.path.abspath(__file__)), "runtime.json")
                with open(runtime_path, "w", encoding="utf-8") as runtime_file:
                    _p6_json.dump({"pid": _p6_os.getpid(), "port": actual,
                                   "url": f"http://{host}:{actual}/"},
                                  runtime_file, ensure_ascii=False)
            except OSError:
                pass

        def serve_forever(self, poll_interval=0.5):
            print(f"P6 实际监听地址: http://{self.server_address[0]}:{self.server_address[1]}/", flush=True)
            super().serve_forever(poll_interval)

    globals()["ThreadingHTTPServer"] = _p6AutoPortServer


_p6_enable_auto_port()

if __name__ == "__main__":
    main()
