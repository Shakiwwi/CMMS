"""Downtime planning for the CMMS: biweekly inspections + fault log + calendar."""
import calendar
import os
import sqlite3
from datetime import date, timedelta

from flask import Blueprint, jsonify, render_template, request

downtime_bp = Blueprint("downtime", __name__)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cmms.db")
INTERVAL_DAYS = 14


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS downtime_events (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               sim_date TEXT NOT NULL,
               kind TEXT NOT NULL,
               note TEXT,
               duration_s INTEGER,
               created_at TEXT DEFAULT CURRENT_TIMESTAMP)"""
    )
    return conn


def _month_grid(year, month, done, planned, faults):
    weeks = []
    for week in calendar.Calendar(0).monthdatescalendar(year, month):
        row = []
        for d in week:
            cls = ""
            if d in done:
                cls = "done"
            elif d in faults:
                cls = "fault"
            elif d in planned:
                cls = "planned"
            row.append({"day": d.day, "in_month": d.month == month, "cls": cls})
        weeks.append(row)
    return {"title": date(year, month, 1).strftime("%B %Y"), "weeks": weeks}


@downtime_bp.route("/api/downtime", methods=["POST"])
def add_event():
    """The HMI posts every downtime event here (JSON)."""
    data = request.get_json(force=True)
    conn = _conn()
    conn.execute(
        "INSERT INTO downtime_events (sim_date, kind, note, duration_s) VALUES (?, ?, ?, ?)",
        (data.get("sim_date", date.today().isoformat()), data.get("kind", "unscheduled"),
         data.get("note", ""), int(data.get("duration_s", 0))),
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True}), 201


@downtime_bp.route("/downtime")
def page():
    conn = _conn()
    rows = conn.execute("SELECT * FROM downtime_events ORDER BY id DESC LIMIT 200").fetchall()
    conn.close()

    scheduled = [date.fromisoformat(r["sim_date"]) for r in rows if r["kind"] == "scheduled"]
    faults = {date.fromisoformat(r["sim_date"]) for r in rows if r["kind"] == "unscheduled"}
    done = set(scheduled)
    last = max(scheduled) if scheduled else None
    anchor = last or date.today()
    next_due = anchor + timedelta(days=INTERVAL_DAYS)
    planned_dates = [next_due + timedelta(days=INTERVAL_DAYS * i) for i in range(4)]
    planned = set(planned_dates)

    # show every month from the first event up to the last planned inspection (max 6 months)
    all_days = done | faults | planned
    last_month = date(max(all_days).year, max(all_days).month, 1)
    first = date(min(all_days).year, min(all_days).month, 1)
    month_list = [first]
    while month_list[-1] < last_month:
        month_list.append((month_list[-1] + timedelta(days=32)).replace(day=1))
    month_list = month_list[-6:]
    months = [_month_grid(m.year, m.month, done, planned, faults) for m in month_list]

    return render_template(
        "downtime.html",
        rows=rows,
        months=months,
        next_due=next_due,
        planned_dates=planned_dates,
        n_scheduled=len(scheduled),
        n_unscheduled=len(faults),
        interval=INTERVAL_DAYS,
    )
