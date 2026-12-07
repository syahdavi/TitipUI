"""Pelacakan pesanan bersama untuk penitip dan agen."""
from pathlib import Path

from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for,
)

from werkzeug.wrappers import Request as UploadRequest

from constants import (
    OFFER_PENDING, OFFER_REJECTED, SLOT_FULL, SLOT_OPEN, SOURCE_BROADCAST,
    STATUS_DIBATALKAN, STATUS_DISETUJUI, STATUS_SEDANG_DIBELI, STATUS_SELESAI, STATUS_SIAP_DIANTAR,
)
from database import get_db
from helpers import login_required
from services.order_service import (
    IN_PROGRESS, can_see_contact, change_status, should_penalize_cancel, verify_pin,
)
from services.upload import MAX_FILE_BYTES, save_receipt

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")
FINAL_STATES = (STATUS_SELESAI, STATUS_DIBATALKAN)


def detail_redirect(order_id):
    """Kembali ke detail setelah tindakan pada satu pesanan."""
    return redirect(url_for("orders.detail", order_id=order_id))


def locked_order(order_id, runner_only=True):
    """Kunci sebelum membaca agar dua aksi tidak memakai status lama yang sama."""
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        abort(404)
    uid = session["user_id"]
    if uid != order["runner_id"] and (runner_only or uid != order["requester_id"]):
        abort(403)
    return order


@orders_bp.get("/")
@login_required
def my_orders():
    """Urutkan pesanan aktif lebih dulu dan hitung jumlah aktif untuk tiap peran."""
    uid = session["user_id"]
    tab = "agen" if request.args.get("tab") == "agen" else "penitip"
    rows = get_db().execute("""
        SELECT o.id, o.requester_id, o.runner_id, source_type, o.status, items_desc, j.service_date,
               pickup_time, pickup_location, c.nama_kantin
        FROM orders o JOIN canteens c ON c.id = o.canteen_id
        LEFT JOIN open_jastips j ON j.id = o.jastip_slot_id
        WHERE o.requester_id = ? OR o.runner_id = ?
        ORDER BY (o.status IN (?, ?)), o.created_at DESC, o.id DESC
    """, (uid, uid, *FINAL_STATES)).fetchall()
    by_role = {"agen": [r for r in rows if r["runner_id"] == uid],
               "penitip": [r for r in rows if r["requester_id"] == uid]}
    counts = {role: sum(r["status"] not in FINAL_STATES for r in orders)
              for role, orders in by_role.items()}
    return render_template("orders/my_orders.html", tab=tab, orders=by_role[tab], counts=counts)


@orders_bp.get("/<int:order_id>")
@login_required
def detail(order_id):
    """Tampilkan kontak dan PIN sesuai identitas pengguna serta status pesanan."""
    db = get_db()
    row = db.execute("""
        SELECT o.*, j.service_date, c.fakultas AS canteen_fakultas, c.nama_kantin, p.nama AS penitip, p.no_wa AS wa_penitip,
               a.nama AS agen, a.no_wa AS wa_agen
        FROM orders o JOIN canteens c ON c.id = o.canteen_id
        LEFT JOIN open_jastips j ON j.id = o.jastip_slot_id
        JOIN users p ON p.id = o.requester_id LEFT JOIN users a ON a.id = o.runner_id
        WHERE o.id = ?
    """, (order_id,)).fetchone()
    if row is None:
        abort(404)
    uid = session["user_id"]
    if uid not in (row["requester_id"], row["runner_id"]):
        flash("Hanya peserta transaksi yang dapat melihat detail pesanan.", "error")
        return redirect(url_for("orders.my_orders"))
    order = dict(row)
    requester = uid == order["requester_id"]
    pin = order.pop("handshake_pin")
    wa_agen, wa_penitip = order.pop("wa_agen"), order.pop("wa_penitip")
    contact = (wa_agen if requester else wa_penitip) if can_see_contact(order) else None
    wa_number = "62" + contact[1:] if contact and contact.startswith("0") else contact
    reviewed = db.execute("SELECT 1 FROM reviews WHERE order_id = ? AND reviewer_id = ?",
                          (order_id, uid)).fetchone()
    steps = (*IN_PROGRESS, STATUS_SELESAI)
    step_index = steps.index(order["status"]) if order["status"] in steps else -1
    return render_template("orders/detail.html", order=order, requester=requester,
                           visible_pin=pin if requester and order["status"] in IN_PROGRESS else None,
                           contact=contact, wa_number=wa_number, reviewed=reviewed,
                           steps=steps, step_index=step_index,
                           penalized=should_penalize_cancel(order["status"]))


@orders_bp.post("/<int:order_id>/start-buying")
@login_required
def start_buying(order_id):
    """Agen mulai membeli pesanan yang telah disetujui."""
    locked_order(order_id)
    if change_status(order_id, STATUS_SEDANG_DIBELI):
        flash("Status diperbarui. Simpan struk setelah membeli.", "success")
    else:
        flash("Pesanan belum bisa mulai dibeli.", "error")
    return detail_redirect(order_id)


@orders_bp.post("/<int:order_id>/ready")
@login_required
def mark_ready(order_id):
    """Simpan harga dan struk bersama transisi ke siap diantar."""
    order = locked_order(order_id)
    if order["status"] != STATUS_SEDANG_DIBELI:
        flash("Struk hanya dapat diunggah saat sedang membeli.", "error")
        return detail_redirect(order_id)
    # Batas 2 MiB berlaku untuk foto. Beri ruang terpisah bagi header multipart
    # dan kolom harga tanpa mengubah batas global milik aplikasi.
    with UploadRequest(request.environ) as upload:
        limit = current_app.config.get("MAX_CONTENT_LENGTH")
        upload.max_content_length = MAX_FILE_BYTES + 64 * 1024
        if limit is not None and limit < MAX_FILE_BYTES:
            upload.max_content_length = limit
        price = upload.form.get("actual_price", type=int)
        if price is None or not 0 < price <= 2**63 - 1:
            flash("Harga asli harus berupa rupiah bulat positif.", "error")
            return detail_redirect(order_id)
        try:
            filename = save_receipt(upload.files.get("receipt"))
        except ValueError as err:
            flash(str(err), "error")
            return detail_redirect(order_id)
    saved = False
    try:
        get_db().execute("UPDATE orders SET receipt_image = ?, actual_price = ? WHERE id = ?",
                         (filename, price, order_id))
        saved = change_status(order_id, STATUS_SIAP_DIANTAR)
    finally:
        if not saved:
            (Path(current_app.config["UPLOAD_FOLDER"]) / filename).unlink(missing_ok=True)
    if saved:
        flash("Struk tersimpan. Pesanan siap diantar.", "success")
    return detail_redirect(order_id)


@orders_bp.post("/<int:order_id>/complete")
@login_required
def complete(order_id):
    """Agen mengonfirmasi serah-terima dengan PIN dari penitip."""
    order = locked_order(order_id)
    if order["status"] != STATUS_SIAP_DIANTAR:
        flash("Pesanan belum siap diserahterimakan.", "error")
    elif not verify_pin(order["handshake_pin"], request.form.get("pin", "")):
        flash("PIN salah. Cek kembali dengan penitip.", "error")
    elif change_status(order_id, STATUS_SELESAI):
        flash("Transaksi selesai! Jangan lupa beri rating.", "success")
    return detail_redirect(order_id)


@orders_bp.post("/<int:order_id>/cancel")
@login_required
def cancel(order_id):
    """Batalkan sekali, pulihkan kuota dan kenakan penalti kepada pembatal."""
    order = locked_order(order_id, runner_only=False)
    if order["status"] in FINAL_STATES:
        flash("Pesanan sudah berakhir.", "error")
        return detail_redirect(order_id)
    db = get_db()
    if should_penalize_cancel(order["status"]):
        db.execute("UPDATE users SET cancel_count = cancel_count + 1 WHERE id = ?",
                   (session["user_id"],))
        if order["jastip_slot_id"]:
            db.execute("""
                UPDATE open_jastips SET used_quota = MAX(0, used_quota - 1),
                    status = CASE WHEN status = ? THEN ? ELSE status END WHERE id = ?
            """, (SLOT_FULL, SLOT_OPEN, order["jastip_slot_id"]))
    if order["source_type"] == SOURCE_BROADCAST:
        db.execute("UPDATE fee_offers SET offer_status = ? WHERE order_id = ? AND offer_status = ?",
                   (OFFER_REJECTED, order_id, OFFER_PENDING))
    if change_status(order_id, STATUS_DIBATALKAN):
        flash("Pesanan dibatalkan.", "success")
    return detail_redirect(order_id)
