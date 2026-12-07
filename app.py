import json
import os
import sqlite3
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request

ROOT = Path(__file__).resolve().parent
CATEGORIES = {
    "commuter": "Commuter",
    "resident": "Resident",
    "faculty": "Faculty and staff",
    "metered": "Metered",
}
MAP_URL = "https://map.wssu.edu/"
RULES_URL = (
    "https://www.wssu.edu/about/offices-and-departments/"
    "business-and-auxiliary-services/parking-transportation/helpful-hints.html"
)


def seed_database(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    catalog = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    with sqlite3.connect(path, isolation_level=None) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS lot (code TEXT PRIMARY KEY)")
        db.execute(
            """CREATE TABLE IF NOT EXISTS designation (
                code TEXT NOT NULL REFERENCES lot(code),
                category TEXT NOT NULL,
                PRIMARY KEY (code, category)
            )"""
        )
        db.execute("DELETE FROM designation")
        db.execute("DELETE FROM lot")
        db.executemany(
            "INSERT INTO lot VALUES (?)",
            [(code,) for code in sorted({code for codes in catalog.values() for code in codes})],
        )
        db.executemany(
            "INSERT INTO designation VALUES (?, ?)",
            [(code, category) for category, codes in catalog.items() for code in codes],
        )
        db.commit()


def create_app(database=None):
    app = Flask(__name__)
    path = Path(database or os.environ.get("SMARTLOT_DB", ROOT / "instance" / "parking.sqlite3"))
    seed_database(path)

    def find_lots(query="", category="", exact_code=None):
        with sqlite3.connect(path) as db:
            rows = db.execute(
                """SELECT lot.code, group_concat(d.category, ',')
                   FROM lot JOIN designation AS d USING (code)
                   WHERE instr(lot.code, ?) > 0
                     AND (? IS NULL OR lot.code = ?)
                     AND (? = '' OR EXISTS (
                       SELECT 1 FROM designation AS f
                       WHERE f.code = lot.code AND f.category = ?
                     ))
                   GROUP BY lot.code
                   ORDER BY (lot.code = ?) DESC, lot.code""",
                (query, exact_code, exact_code, category, category, query),
            ).fetchall()
        return [
            {"code": code, "categories": [CATEGORIES[key] for key in keys.split(",")]}
            for code, keys in rows
        ]

    def filters():
        query = request.args.get("q", "").strip().upper()
        query = query.removeprefix("LOT ")[:32].strip()
        category = request.args.get("category", "")
        if category and category not in CATEGORIES:
            abort(400, description="Choose a listed parking designation.")
        return query, category

    @app.context_processor
    def resource_links():
        return {"map_url": MAP_URL, "rules_url": RULES_URL}

    @app.get("/")
    def directory():
        query, category = filters()
        return render_template(
            "index.html", lots=find_lots(query, category), query=query,
            selected=category, categories=CATEGORIES,
        )

    @app.get("/lot/<path:code>")
    def lot_detail(code):
        results = find_lots(exact_code=code.upper())
        if not results:
            abort(404, description="That lot is outside this directory.")
        return render_template("detail.html", lot=results[0])

    @app.get("/api/lots")
    def api_lots():
        return jsonify(lots=find_lots(*filters()), map_url=MAP_URL)

    @app.get("/health")
    def health():
        return jsonify(status="ok", lots=len(find_lots()))

    @app.errorhandler(400)
    @app.errorhandler(404)
    def show_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error=error.description), error.code
        return render_template("error.html", error=error), error.code

    return app
