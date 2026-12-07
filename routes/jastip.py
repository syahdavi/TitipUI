"""Jadwal agen dan permintaan titip langsung (Mode 2)."""
import re
from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from constants import (
    FAKULTAS_LIST, SLOT_CLOSED, SLOT_FULL, SLOT_OPEN, SOURCE_OPEN_JASTIP,
    STATUS_DIBATALKAN, STATUS_DISETUJUI, STATUS_NEGOSIASI,
)
from database import get_db
from helpers import login_required
from services.cod_limit import get_cod_limit, is_within_cod_limit
from services.order_service import change_status, generate_pin
from services.trust import get_user_stats

jastip_bp = Blueprint("jastip", __name__, url_prefix="/jastip")
TIME = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
SLOT_QUERY = """
    SELECT j.*, c.fakultas AS canteen_fakultas, c.nama_kantin, u.nama, u.fakultas
    FROM open_jastips j JOIN canteens c ON c.id = j.canteen_id
    JOIN users u ON u.id = j.runner_id
"""


def today_wib():
    """Tanggal kampus UI terlepas dari zona waktu server."""
    return datetime.now(timezone(timedelta(hours=7))).date().isoformat()


def schedule_date(value, today):
    """Terima tanggal kalender hari ini atau sesudahnya dalam format ISO."""
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError("Pilih tanggal jadwal yang valid.") from None
    if parsed.isoformat() != value or value < today:
        raise ValueError("Pilih tanggal hari ini atau sesudahnya.")
    return value


def number(raw, label, minimum=0):
    """Baca bilangan bulat yang bisa disimpan SQLite."""
    try:
        value = int(raw)
        if minimum <= value <= 2**63 - 1:
            return value
    except (TypeError, ValueError):
        pass
    raise ValueError(f"{label} harus berupa bilangan bulat minimal {minimum} dalam rentang yang didukung.")


def canteens():
    """Ambil pilihan kantin untuk filter dan formulir."""
    return get_db().execute("SELECT id, nama_kantin, fakultas, jam_buka FROM canteens ORDER BY nama_kantin").fetchall()


@jastip_bp.get("/")
def list_agents():
    """Tampilkan jadwal aktif dan penuh, sesuai kantin dan jam pilihan."""
    today = today_wib()
    try:
        day = schedule_date(request.args.get("service_date", today), today)
    except ValueError as err:
        flash(str(err), "error")
        return redirect(url_for("jastip.list_agents"))
    sql = SLOT_QUERY + " WHERE j.status IN (?, ?) AND j.service_date = ?"
    params = [SLOT_OPEN, SLOT_FULL, day]
    if request.args.get("canteen_id"):
        sql += " AND j.canteen_id = ?"
        params.append(request.args["canteen_id"])
    if request.args.get("jam"):
        sql += " AND ? BETWEEN j.available_start AND j.available_end"
        params.append(request.args["jam"])
    if request.args.get("hanya_tersedia"):
        sql += " AND j.status = ?"
        params.append(SLOT_OPEN)
    sql += " ORDER BY (j.status = ?) DESC, j.available_start, j.id DESC"
    slots = get_db().execute(sql, [*params, SLOT_OPEN]).fetchall()
    badges = {uid: get_user_stats(uid)["badge"] for uid in {s["runner_id"] for s in slots}}
    return render_template("jastip/list_agents.html", slots=slots, canteens=canteens(), badges=badges, day=day, today=today)


@jastip_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_slot():
    """Validasi jam, kuota dan fee lalu terbitkan jadwal agen."""
    today = today_wib()
    choices = canteens()
    if request.method == "POST":
        form = request.form
        try:
            day = schedule_date(form.get("service_date", today), today)
            canteen_id = number(form.get("canteen_id"), "Kantin", 1)
            canteen = next((c for c in choices if c["id"] == canteen_id), None)
            if canteen is None:
                raise ValueError("Pilih kantin yang tersedia.")
            start, end = form.get("available_start", ""), form.get("available_end", "")
            if not TIME.fullmatch(start) or not TIME.fullmatch(end) or start >= end:
                raise ValueError("Jam selesai harus setelah jam mulai pada hari yang sama.")
            hours = (canteen["jam_buka"] or "").split("-")
            if len(hours) != 2:
                raise ValueError("Jam buka kantin ini belum tersedia.")
            opening, closing = (hour.strip() for hour in hours)
            if start < opening or end > closing:
                raise ValueError(f"Jadwal harus dalam jam buka kantin, {opening}–{closing} WIB.")
            area = form.get("delivery_area", "").strip()
            if not area:
                raise ValueError("Isi area antar.")
            quota = None if form.get("unlimited") else number(form.get("max_quota"), "Kuota", 1)
            fee = number(form.get("default_fee"), "Tarif")
        except ValueError as err:
            flash(str(err), "error")
        else:
            db = get_db()
            db.execute("""
                INSERT INTO open_jastips (runner_id, canteen_id, service_date, available_start, available_end,
                    delivery_area, max_quota, default_fee, is_negotiable, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (session["user_id"], canteen_id, day, start, end, area, quota, fee,
                  int(bool(form.get("is_negotiable"))), SLOT_OPEN))
            db.commit()
            flash("Jadwal jastip diterbitkan.", "success")
            return redirect(url_for("jastip.list_agents", service_date=day))
    return render_template("jastip/new_slot.html", canteens=choices, today=today)


@jastip_bp.post("/<int:slot_id>/close")
@login_required
def close_slot(slot_id):
    """Tutup penerimaan titipan pada jadwal milik agen."""
    db = get_db()
    result = db.execute("UPDATE open_jastips SET status = ? WHERE id = ? AND runner_id = ?",
                        (SLOT_CLOSED, slot_id, session["user_id"]))
    if not result.rowcount:
        abort(404)
    db.commit()
    flash("Jadwal ditutup.", "success")
    return redirect(url_for("jastip.list_agents"))


@jastip_bp.route("/<int:slot_id>/order", methods=["GET", "POST"])
@login_required
def order_to_agent(slot_id):
    """Catat permintaan titip setelah mengecek jadwal dan batas COD."""
    db = get_db()
    if request.method == "POST":
        db.execute("BEGIN IMMEDIATE")
    slot = db.execute(SLOT_QUERY + " WHERE j.id = ?", (slot_id,)).fetchone()
    if slot is None:
        abort(404)
    uid = session["user_id"]
    if slot["service_date"] < today_wib():
        flash("Tanggal jadwal ini sudah berlalu.", "error")
        return redirect(url_for("jastip.list_agents"))
    if slot["runner_id"] == uid or slot["status"] != SLOT_OPEN:
        flash("Pilih jadwal agen lain yang masih tersedia.", "error")
        return redirect(url_for("jastip.list_agents"))
    if request.method == "POST":
        form = request.form
        try:
            items = form.get("items_desc", "").strip()
            place = form.get("pickup_location")
            detail = form.get("pickup_detail", "").strip()
            time = form.get("pickup_time", "")
            if not items or not detail or place not in FAKULTAS_LIST:
                raise ValueError("Lengkapi daftar makanan, area dan detail serah-terima.")
            if not TIME.fullmatch(time) or not slot["available_start"] <= time <= slot["available_end"]:
                raise ValueError("Pilih jam serah-terima dalam rentang jadwal agen.")
            price = number(form.get("estimated_price"), "Estimasi harga", 1)
            if not is_within_cod_limit(uid, price):
                limit = f"{get_cod_limit(uid):,}".replace(",", ".")
                raise ValueError(f"Estimasi melebihi batas COD akunmu, Rp{limit}.")
            fee = slot["default_fee"]
            if slot["is_negotiable"] and form.get("proposed_fee", "").strip():
                fee = number(form["proposed_fee"], "Usulan fee")
        except ValueError as err:
            db.rollback()
            flash(str(err), "error")
        else:
            result = db.execute("""
                INSERT INTO orders (source_type, jastip_slot_id, requester_id, runner_id,
                    canteen_id, items_desc, notes, estimated_price, proposed_fee, pickup_location,
                    pickup_detail, pickup_time, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (SOURCE_OPEN_JASTIP, slot_id, uid, slot["runner_id"], slot["canteen_id"],
                  items, form.get("notes", "").strip(), price, fee, place, detail, time, STATUS_NEGOSIASI))
            db.commit()
            flash("Titipan dikirim. Tunggu persetujuan agen.", "success")
            return redirect(url_for("orders.detail", order_id=result.lastrowid))
    return render_template("jastip/order_form.html", slot=slot, places=FAKULTAS_LIST,
                           cod_limit=get_cod_limit(uid))


def pending_order(order_id):
    """Kunci transaksi sebelum memeriksa pemilik dan status permintaan."""
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    order = db.execute("SELECT * FROM orders WHERE id = ? AND source_type = ?",
                       (order_id, SOURCE_OPEN_JASTIP)).fetchone()
    if order is None:
        abort(404)
    if order["runner_id"] != session["user_id"]:
        abort(403)
    return order


@jastip_bp.post("/orders/<int:order_id>/approve")
@login_required
def approve_order(order_id):
    """Reservasi kuota dan terbitkan PIN dalam satu transaksi."""
    order = pending_order(order_id)
    db = get_db()
    if order["status"] != STATUS_NEGOSIASI:
        flash("Permintaan ini sudah diproses.", "error")
    else:
        updated = db.execute("""
            UPDATE open_jastips SET used_quota = used_quota + 1,
                status = CASE WHEN used_quota + 1 >= max_quota THEN ? ELSE ? END
            WHERE id = ? AND status = ? AND service_date >= ? AND (max_quota IS NULL OR used_quota < max_quota)
        """, (SLOT_FULL, SLOT_OPEN, order["jastip_slot_id"], SLOT_OPEN, today_wib()))
        if updated.rowcount:
            db.execute("UPDATE orders SET agreed_fee = proposed_fee, handshake_pin = ? WHERE id = ?",
                       (generate_pin(), order_id))
            if change_status(order_id, STATUS_DISETUJUI):
                flash("Pesanan disetujui.", "success")
        else:
            flash("Kuota jadwalmu sudah penuh atau jadwal sudah berakhir.", "error")
    return redirect(url_for("orders.detail", order_id=order_id))


@jastip_bp.post("/orders/<int:order_id>/reject")
@login_required
def reject_order(order_id):
    """Tolak permintaan yang belum disetujui tanpa penalti."""
    order = pending_order(order_id)
    if order["status"] == STATUS_NEGOSIASI and change_status(order_id, STATUS_DIBATALKAN):
        flash("Permintaan ditolak.", "success")
    else:
        flash("Permintaan ini sudah diproses.", "error")
    return redirect(url_for("orders.detail", order_id=order_id))
