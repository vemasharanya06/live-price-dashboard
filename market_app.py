import os
import threading
import time

import mysql.connector
import requests
from flask import Flask, jsonify, request, send_file

DB = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
}
URL = "https://api.coingecko.com/api/v3/simple/price"

app = Flask(__name__)


def connect():
    return mysql.connector.connect(database="market", **DB)


def setup():
    conn = mysql.connector.connect(**DB)
    cur = conn.cursor()
    cur.execute("CREATE DATABASE IF NOT EXISTS market")
    cur.execute(
        """CREATE TABLE IF NOT EXISTS market.prices (
               id INT AUTO_INCREMENT PRIMARY KEY,
               price DECIMAL(18,2) NOT NULL,
               fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS market.alerts (
               id INT AUTO_INCREMENT PRIMARY KEY,
               target DECIMAL(18,2) NOT NULL,
               direction ENUM('above','below') NOT NULL,
               triggered_at TIMESTAMP NULL)"""
    )
    conn.close()


def fetch_loop():
    """Extract the Bitcoin price, validate it, and load it into MySQL."""
    while True:
        try:
            res = requests.get(URL, params={"ids": "bitcoin", "vs_currencies": "inr"}, timeout=10)
            res.raise_for_status()
            price = float(res.json()["bitcoin"]["inr"])
            if price > 0:
                conn = connect()
                cur = conn.cursor()
                cur.execute("INSERT INTO prices (price) VALUES (%s)", (price,))
                cur.execute(
                    """UPDATE alerts SET triggered_at = NOW() WHERE triggered_at IS NULL
                       AND ((direction = 'above' AND %s >= target) OR (direction = 'below' AND %s <= target))""",
                    (price, price),
                )
                conn.commit()
                conn.close()
        except Exception as err:
            print("Fetch failed:", err)
        time.sleep(60)


@app.get("/")
def home():
    return send_file("market.html")


@app.get("/api/prices")
def prices():
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT price, fetched_at FROM prices ORDER BY id DESC LIMIT 60")
    rows = cur.fetchall()
    conn.close()
    return jsonify([{"price": float(p), "time": t.strftime("%H:%M")} for p, t in reversed(rows)])


@app.route("/api/alerts", methods=["GET", "POST"])
def alerts():
    conn = connect()
    try:
        cur = conn.cursor()
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            try:
                target = float(data.get("target"))
            except (TypeError, ValueError):
                return jsonify(error="Enter a number"), 400
            if not 0 < target < 1e15 or data.get("direction") not in ("above", "below"):
                return jsonify(error="Invalid alert"), 400
            cur.execute("INSERT INTO alerts (target, direction) VALUES (%s, %s)", (target, data["direction"]))
            conn.commit()
        cur.execute("SELECT target, direction, triggered_at FROM alerts ORDER BY id DESC LIMIT 20")
        return jsonify([{"target": float(t), "direction": d, "triggered": at is not None} for t, d, at in cur.fetchall()])
    finally:
        conn.close()


if __name__ == "__main__":
    setup()
    threading.Thread(target=fetch_loop, daemon=True).start()
    app.run(port=5000)
