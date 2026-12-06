"""Blueprint Mode 1: Menu Siaran / Request Titip (Anggota 2 — CP3 s.d. CP7).

Mencakup:
- Feed Menu Siaran dengan pencarian & filter aman (query berparameter `?`)
- Form Buat Pesanan Titip + API JSON rekomendasi fee antar-fakultas
- Validasi batas estimasi belanja COD berbasis reputasi akun
- Detail pesanan, Ambil Langsung (1 agen boleh banyak pesanan),
  Ajukan Tawar Fee, serta Terima/Tolak tawaran (auto-tolak tawaran lain)
"""

from datetime import datetime
import re
import secrets
from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.routing import BuildError

from constants import (
    FAKULTAS_LIST,
    OFFER_ACCEPTED,
    OFFER_PENDING,
    OFFER_REJECTED,
    SOURCE_BROADCAST,
    STATUS_DIBATALKAN,
    STATUS_DISETUJUI,
    STATUS_NEGOSIASI,
    STATUS_SEDANG_DIBELI,
    STATUS_SELESAI,
    STATUS_SIAP_DIANTAR,
    STATUS_TERBUKA,
)
from database import get_db
from helpers import login_required
from services.cod_limit import (
    COD_LIMIT_TRUSTED,
    TRUSTED_MIN_COMPLETED,
    TRUSTED_MIN_RATING,
    get_cod_limit,
    is_within_cod_limit,
)
from services.fee_calculator import get_zone, recommend_fee
from services.trust import get_user_stats

broadcast_bp = Blueprint("broadcast", __name__, url_prefix="/broadcast")

TIME_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$", re.ASCII)
MAX_OFFER_MESSAGE_LEN = 200
MAX_ITEMS_LEN = 300
MAX_NOTES_LEN = 300

# Whitelist pengurutan agar input user tidak pernah disambung langsung ke SQL
SORT_CLAUSES = {
    "terbaru": "o.created_at DESC, o.id DESC",
    "fee_tertinggi": "COALESCE(o.proposed_fee, 0) DESC, o.id DESC",
    "jam_terdekat": "o.pickup_time ASC, o.id DESC",
}

STATUS_LABELS = {
    STATUS_TERBUKA: ("Terbuka", "bg-sky-50 border-sky-200 text-sky-800"),
    STATUS_NEGOSIASI: ("Negosiasi", "bg-makara-soft border-makara text-navy"),
    STATUS_DISETUJUI: ("Disetujui", "bg-indigo-50 border-indigo-200 text-indigo-800"),
    STATUS_SEDANG_DIBELI: ("Sedang Dibeli", "bg-amber-50 border-amber-200 text-amber-800"),
    STATUS_SIAP_DIANTAR: ("Siap Diantar", "bg-purple-50 border-purple-200 text-purple-800"),
    STATUS_SELESAI: ("Selesai", "bg-emerald-50 border-emerald-200 text-emerald-800"),
    STATUS_DIBATALKAN: ("Dibatalkan", "bg-slate-100 border-slate-200 text-slate-600"),
}

FALLBACK_TRANSITIONS = {
    STATUS_TERBUKA: {STATUS_NEGOSIASI, STATUS_DISETUJUI, STATUS_DIBATALKAN},
    STATUS_NEGOSIASI: {STATUS_TERBUKA, STATUS_DISETUJUI, STATUS_DIBATALKAN},
    STATUS_DISETUJUI: {STATUS_SEDANG_DIBELI, STATUS_DIBATALKAN},
    STATUS_SEDANG_DIBELI: {STATUS_SIAP_DIANTAR, STATUS_DIBATALKAN},
    STATUS_SIAP_DIANTAR: {STATUS_SELESAI, STATUS_DIBATALKAN},
    STATUS_SELESAI: set(),
    STATUS_DIBATALKAN: set(),
}

BULAN_ID = (
    "", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
)


def _generate_pin():
    """Gunakan `services.order_service.generate_pin()` jika sudah ada (A3), atau fallback aman."""
    try:
        from services.order_service import generate_pin  # type: ignore[import-not-found]
        return generate_pin()
    except ImportError:
        return f"{secrets.randbelow(10000):04d}"


def _change_status(order_id, new_status):
    """Gunakan `services.order_service.change_status()` jika sudah ada (A3), atau fallback aman."""
    try:
        from services.order_service import change_status  # type: ignore[import-not-found]
        return change_status(order_id, new_status)
    except ImportError:
        db = get_db()
        row = db.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            return False
        if new_status not in FALLBACK_TRANSITIONS.get(row["status"], set()):
            return False
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        db.commit()
        return True


def _orders_detail_url(order_id, fallback_endpoint="broadcast.detail"):
    """Arahkan ke `orders.detail` jika sudah dibuat A3, atau fallback aman."""
    try:
        return url_for("orders.detail", order_id=order_id)
    except BuildError:
        if fallback_endpoint == "broadcast.detail":
            return url_for("broadcast.detail", order_id=order_id)
        return url_for(fallback_endpoint)


def _parse_optional_nonneg_int(raw_value):
    """Parse string menjadi int >= 0, atau `None` jika kosong / tidak valid."""
    text = (raw_value or "").strip().replace(".", "").replace(",", "")
    if not text:
        return None
    if not text.isdigit():
        return None
    return int(text)


def _badge_style(badge_text):
    """Class Tailwind ringkas sesuai Trust Badge."""
    if "Hati-hati" in badge_text:
        return "bg-rose-50 border-rose-200 text-rose-800"
    if "Terpercaya" in badge_text:
        return "bg-makara-soft border-makara text-navy"
    if "Aktif" in badge_text:
        return "bg-emerald-50 border-emerald-200 text-emerald-800"
    return "bg-canvas border-line text-ink-muted"


def _format_waktu_singkat(timestamp_str):
    """Ubah `YYYY-MM-DD HH:MM:SS` menjadi `6 Des, 12:15`."""
    if not timestamp_str:
        return "-"
    try:
        dt = datetime.strptime(str(timestamp_str)[:19], "%Y-%m-%d %H:%M:%S")
        return f"{dt.day} {BULAN_ID[dt.month]}, {dt.strftime('%H:%M')}"
    except ValueError:
        return str(timestamp_str)


@broadcast_bp.route("/")
def feed():
    """Halaman Menu Siaran (Mode 1) dengan pencarian dan filter aman."""
    db = get_db()
    canteens = db.execute(
        "SELECT id, nama_kantin, fakultas FROM canteens ORDER BY nama_kantin ASC"
    ).fetchall()

    # Baca parameter filter dari query string (GET)
    raw_canteen = request.args.get("canteen_id", "").strip()
    jam_dari = request.args.get("jam_dari", "").strip()
    jam_sampai = request.args.get("jam_sampai", "").strip()
    raw_fee_min = request.args.get("fee_min", "").strip()
    raw_fee_max = request.args.get("fee_max", "").strip()
    q = request.args.get("q", "").strip()
    urut = request.args.get("urut", "terbaru").strip()
    if urut not in SORT_CLAUSES:
        urut = "terbaru"

    sql = """
        SELECT
            o.id,
            o.requester_id,
            o.canteen_id,
            o.items_desc,
            o.notes,
            o.estimated_price,
            o.proposed_fee,
            o.pickup_location,
            o.pickup_detail,
            o.pickup_time,
            o.status,
            o.created_at,
            c.nama_kantin,
            c.fakultas AS canteen_fakultas,
            u.nama AS requester_nama,
            u.fakultas AS requester_fakultas,
            (
                SELECT COUNT(*)
                FROM fee_offers fo
                WHERE fo.order_id = o.id AND fo.offer_status = ?
            ) AS pending_offer_count
        FROM orders o
        JOIN canteens c ON c.id = o.canteen_id
        JOIN users u ON u.id = o.requester_id
        WHERE o.source_type = ?
          AND o.status IN (?, ?)
    """
    params = [OFFER_PENDING, SOURCE_BROADCAST, STATUS_TERBUKA, STATUS_NEGOSIASI]

    canteen_id = _parse_optional_nonneg_int(raw_canteen)
    if canteen_id:
        sql += " AND o.canteen_id = ?"
        params.append(canteen_id)

    if TIME_PATTERN.match(jam_dari):
        sql += " AND o.pickup_time >= ?"
        params.append(jam_dari)
    else:
        jam_dari = ""

    if TIME_PATTERN.match(jam_sampai):
        sql += " AND o.pickup_time <= ?"
        params.append(jam_sampai)
    else:
        jam_sampai = ""

    fee_min = _parse_optional_nonneg_int(raw_fee_min)
    if fee_min is not None:
        sql += " AND COALESCE(o.proposed_fee, 0) >= ?"
        params.append(fee_min)

    fee_max = _parse_optional_nonneg_int(raw_fee_max)
    if fee_max is not None:
        sql += " AND COALESCE(o.proposed_fee, 0) <= ?"
        params.append(fee_max)

    if q:
        like_term = f"%{q}%"
        sql += (
            " AND (o.items_desc LIKE ? OR COALESCE(o.notes, '') LIKE ? "
            "OR o.pickup_location LIKE ? OR COALESCE(o.pickup_detail, '') LIKE ?)"
        )
        params.extend([like_term, like_term, like_term, like_term])

    sql += f" ORDER BY {SORT_CLAUSES[urut]}"
    rows = db.execute(sql, params).fetchall()

    # Cache get_user_stats per user_id agar tidak mengulang query yang sama
    stats_cache = {}
    orders = []
    current_uid = session.get("user_id")
    for row in rows:
        uid = row["requester_id"]
        if uid not in stats_cache:
            stats_cache[uid] = get_user_stats(uid)
        req_stats = stats_cache[uid]
        label, st_class = STATUS_LABELS.get(row["status"], (row["status"], "bg-canvas border-line text-ink-muted"))
        orders.append(
            {
                "row": row,
                "status_label": label,
                "status_class": st_class,
                "requester_badge": req_stats["badge"],
                "requester_badge_class": _badge_style(req_stats["badge"]),
                "requester_rating": req_stats["avg_rating"],
                "is_mine": current_uid is not None and uid == current_uid,
            }
        )

    filters = {
        "canteen_id": str(canteen_id) if canteen_id else "",
        "jam_dari": jam_dari,
        "jam_sampai": jam_sampai,
        "fee_min": str(fee_min) if fee_min is not None else "",
        "fee_max": str(fee_max) if fee_max is not None else "",
        "q": q,
        "urut": urut,
    }
    has_active_filter = any(
        [filters["canteen_id"], jam_dari, jam_sampai, filters["fee_min"], filters["fee_max"], q]
    )

    return render_template(
        "broadcast/feed.html",
        canteens=canteens,
        orders=orders,
        filters=filters,
        has_active_filter=has_active_filter,
    )


@broadcast_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_order():
    """Form membuat pesanan titip baru (Mode 1 — Menu Siaran)."""
    db = get_db()
    user_id = session["user_id"]
    canteens = db.execute(
        "SELECT id, nama_kantin, fakultas, jam_buka FROM canteens ORDER BY nama_kantin ASC"
    ).fetchall()
    canteen_ids = {row["id"] for row in canteens}

    cod_limit = get_cod_limit(user_id)
    user_stats = get_user_stats(user_id)
    form_data = {}
    errors = []

    if request.method == "POST":
        raw_canteen = request.form.get("canteen_id", "").strip()
        items_desc = request.form.get("items_desc", "").strip()
        notes = request.form.get("notes", "").strip()
        raw_price = request.form.get("estimated_price", "").strip()
        pickup_location = request.form.get("pickup_location", "").strip()
        pickup_detail = request.form.get("pickup_detail", "").strip()
        pickup_time = request.form.get("pickup_time", "").strip()
        raw_fee = request.form.get("proposed_fee", "").strip()

        form_data = {
            "canteen_id": raw_canteen,
            "items_desc": items_desc,
            "notes": notes,
            "estimated_price": raw_price,
            "pickup_location": pickup_location,
            "pickup_detail": pickup_detail,
            "pickup_time": pickup_time,
            "proposed_fee": raw_fee,
        }

        canteen_id = _parse_optional_nonneg_int(raw_canteen)
        if not canteen_id or canteen_id not in canteen_ids:
            errors.append("Silakan pilih kantin tujuan UI yang valid.")

        if len(items_desc) < 2:
            errors.append("Daftar makanan/minuman wajib diisi (minimal 2 karakter).")
        elif len(items_desc) > MAX_ITEMS_LEN:
            errors.append(f"Daftar makanan maksimal {MAX_ITEMS_LEN} karakter.")

        if len(notes) > MAX_NOTES_LEN:
            errors.append(f"Catatan khusus maksimal {MAX_NOTES_LEN} karakter.")

        estimated_price = _parse_optional_nonneg_int(raw_price)
        if estimated_price is None or estimated_price <= 0:
            errors.append("Estimasi harga makanan harus berupa angka bulat positif.")
        elif not is_within_cod_limit(user_id, estimated_price):
            limit_text = f"Rp{cod_limit:,}".replace(",", ".")
            errors.append(
                f"Estimasi belanja melebihi batas COD akunmu saat ini (maksimal {limit_text})."
            )

        if pickup_location not in FAKULTAS_LIST:
            errors.append("Silakan pilih fakultas/area serah-terima dari daftar.")

        if not TIME_PATTERN.match(pickup_time):
            errors.append("Waktu pengambilan wajib diisi dengan format jam valid (HH:MM).")

        proposed_fee = _parse_optional_nonneg_int(raw_fee)
        if proposed_fee is None or proposed_fee < 0:
            errors.append("Usulan fee awal harus berupa angka bulat (minimal 0).")

        if not errors:
            cursor = db.execute(
                """
                INSERT INTO orders (
                    source_type, jastip_slot_id, requester_id, runner_id,
                    canteen_id, items_desc, notes, estimated_price,
                    proposed_fee, pickup_location, pickup_detail, pickup_time,
                    status
                )
                VALUES (?, NULL, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    SOURCE_BROADCAST,
                    user_id,
                    canteen_id,
                    items_desc,
                    notes or None,
                    estimated_price,
                    proposed_fee,
                    pickup_location,
                    pickup_detail or None,
                    pickup_time,
                    STATUS_TERBUKA,
                ),
            )
            db.commit()
            flash("Pesanan berhasil disiarkan di Menu Siaran!", "success")
            return redirect(url_for("broadcast.detail", order_id=cursor.lastrowid))

    return render_template(
        "broadcast/new_order.html",
        canteens=canteens,
        fakultas_list=FAKULTAS_LIST,
        cod_limit=cod_limit,
        cod_limit_trusted=COD_LIMIT_TRUSTED,
        trusted_min_completed=TRUSTED_MIN_COMPLETED,
        trusted_min_rating=TRUSTED_MIN_RATING,
        user_stats=user_stats,
        form_data=form_data,
        errors=errors,
    )


@broadcast_bp.route("/api/recommend-fee")
def recommend_fee_api():
    """API JSON untuk tombol 'Hitung Rekomendasi Fee' berbasis zona kampus UI."""
    canteen_id = _parse_optional_nonneg_int(request.args.get("canteen_id", ""))
    pickup = request.args.get("pickup", "").strip()
    price = _parse_optional_nonneg_int(request.args.get("price", ""))

    if not canteen_id or not pickup or price is None:
        return (
            jsonify(
                {"error": "Lengkapi kantin tujuan, lokasi serah-terima, dan estimasi harga dulu."}
            ),
            400,
        )

    canteen = get_db().execute(
        "SELECT nama_kantin, fakultas FROM canteens WHERE id = ?",
        (canteen_id,),
    ).fetchone()
    if canteen is None:
        return jsonify({"error": "Kantin tidak ditemukan."}), 404

    if pickup not in FAKULTAS_LIST:
        return jsonify({"error": "Lokasi serah-terima tidak valid."}), 400

    fee = recommend_fee(canteen["fakultas"], pickup, price)
    zone_distance = abs(get_zone(canteen["fakultas"]) - get_zone(pickup))
    formatted = f"Rp{fee:,}".replace(",", ".")

    return jsonify(
        {
            "fee": fee,
            "formatted": formatted,
            "canteen_fakultas": canteen["fakultas"],
            "pickup_fakultas": pickup,
            "zone_distance": zone_distance,
        }
    )


@broadcast_bp.route("/<int:order_id>")
def detail(order_id):
    """Halaman detail pesanan Menu Siaran (ambil langsung & negosiasi fee)."""
    db = get_db()
    order = db.execute(
        """
        SELECT
            o.id,
            o.source_type,
            o.requester_id,
            o.runner_id,
            o.canteen_id,
            o.items_desc,
            o.notes,
            o.estimated_price,
            o.proposed_fee,
            o.agreed_fee,
            o.pickup_location,
            o.pickup_detail,
            o.pickup_time,
            o.status,
            o.created_at,
            c.nama_kantin,
            c.fakultas AS canteen_fakultas,
            c.lokasi_singkat AS canteen_lokasi,
            req.nama AS requester_nama,
            req.fakultas AS requester_fakultas,
            run.nama AS runner_nama,
            run.fakultas AS runner_fakultas
        FROM orders o
        JOIN canteens c ON c.id = o.canteen_id
        JOIN users req ON req.id = o.requester_id
        LEFT JOIN users run ON run.id = o.runner_id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()

    if order is None:
        return (
            render_template(
                "placeholder.html",
                page_title="Pesanan Tidak Ditemukan",
                owner="Menu Siaran",
                description=f"Pesanan #{order_id} tidak ditemukan di sistem TitipUI.",
            ),
            404,
        )

    current_uid = session.get("user_id")
    is_requester = current_uid is not None and current_uid == order["requester_id"]
    is_runner = current_uid is not None and current_uid == order["runner_id"]
    is_open = order["status"] in (STATUS_TERBUKA, STATUS_NEGOSIASI)

    req_stats = get_user_stats(order["requester_id"])
    recommended_fee = recommend_fee(
        order["canteen_fakultas"],
        order["pickup_location"],
        order["estimated_price"],
    )

    offer_rows = db.execute(
        """
        SELECT
            fo.id,
            fo.runner_id,
            fo.offered_fee,
            fo.message,
            fo.offer_status,
            fo.created_at,
            u.nama AS runner_nama,
            u.fakultas AS runner_fakultas
        FROM fee_offers fo
        JOIN users u ON u.id = fo.runner_id
        WHERE fo.order_id = ?
        ORDER BY
            CASE fo.offer_status WHEN 'pending' THEN 0 WHEN 'accepted' THEN 1 ELSE 2 END,
            fo.created_at DESC,
            fo.id DESC
        """,
        (order_id,),
    ).fetchall()

    pending_offers = []
    history_offers = []
    my_pending_offer = None
    stats_cache = {}

    for row in offer_rows:
        rid = row["runner_id"]
        if rid not in stats_cache:
            stats_cache[rid] = get_user_stats(rid)
        item = {
            "id": row["id"],
            "runner_id": rid,
            "runner_nama": row["runner_nama"],
            "runner_fakultas": row["runner_fakultas"],
            "runner_badge": stats_cache[rid]["badge"],
            "runner_badge_class": _badge_style(stats_cache[rid]["badge"]),
            "runner_rating": stats_cache[rid]["avg_rating"],
            "offered_fee": int(row["offered_fee"]),
            "message": (row["message"] or "").strip(),
            "offer_status": row["offer_status"],
            "waktu": _format_waktu_singkat(row["created_at"]),
        }
        if row["offer_status"] == OFFER_PENDING:
            pending_offers.append(item)
            if current_uid is not None and rid == current_uid:
                my_pending_offer = item
        else:
            history_offers.append(item)

    status_label, status_class = STATUS_LABELS.get(
        order["status"], (order["status"], "bg-canvas border-line text-ink-muted")
    )

    return render_template(
        "broadcast/detail.html",
        order=order,
        created_label=_format_waktu_singkat(order["created_at"]),
        status_label=status_label,
        status_class=status_class,
        req_stats=req_stats,
        req_badge_class=_badge_style(req_stats["badge"]),
        recommended_fee=recommended_fee,
        is_requester=is_requester,
        is_runner=is_runner,
        is_open=is_open,
        pending_offers=pending_offers,
        history_offers=history_offers,
        my_pending_offer=my_pending_offer,
        max_offer_msg_len=MAX_OFFER_MESSAGE_LEN,
        tracking_url=_orders_detail_url(order["id"], fallback_endpoint="orders.my_orders"),
    )


@broadcast_bp.route("/<int:order_id>/take", methods=["POST"])
@login_required
def take_order(order_id):
    """Agen langsung mengambil pesanan sesuai usulan fee awal.

    Tidak ada batasan jumlah pesanan aktif per agen (aturan: 1 agen boleh banyak pesanan).
    """
    db = get_db()
    user_id = session["user_id"]

    order = db.execute(
        "SELECT id, source_type, requester_id, proposed_fee, status FROM orders WHERE id = ?",
        (order_id,),
    ).fetchone()

    if order is None or order["source_type"] != SOURCE_BROADCAST:
        flash("Pesanan Menu Siaran tidak ditemukan.", "error")
        return redirect(url_for("broadcast.feed"))

    if order["requester_id"] == user_id:
        flash("Kamu tidak bisa mengambil pesananmu sendiri.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    if order["status"] not in (STATUS_TERBUKA, STATUS_NEGOSIASI):
        flash("Pesanan ini sudah diambil atau tidak lagi terbuka.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    pin = _generate_pin()
    agreed_fee = int(order["proposed_fee"] or 0)

    cursor = db.execute(
        """
        UPDATE orders
        SET runner_id = ?, agreed_fee = ?, handshake_pin = ?
        WHERE id = ? AND status IN (?, ?)
        """,
        (user_id, agreed_fee, pin, order_id, STATUS_TERBUKA, STATUS_NEGOSIASI),
    )
    if cursor.rowcount == 0:
        db.rollback()
        flash("Pesanan baru saja diambil agen lain.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    # Tolak semua tawaran pending lain pada pesanan yang sama
    db.execute(
        """
        UPDATE fee_offers
        SET offer_status = ?
        WHERE order_id = ? AND offer_status = ?
        """,
        (OFFER_REJECTED, order_id, OFFER_PENDING),
    )

    if not _change_status(order_id, STATUS_DISETUJUI):
        db.rollback()
        flash("Gagal memperbarui status pesanan.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    flash("Pesanan berhasil diambil! Status kini Disetujui dan PIN serah-terima sudah dibuat.", "success")
    return redirect(_orders_detail_url(order_id, fallback_endpoint="broadcast.detail"))


@broadcast_bp.route("/<int:order_id>/offer", methods=["POST"])
@login_required
def make_offer(order_id):
    """Agen mengajukan tawaran fee baru beserta pesan singkat."""
    db = get_db()
    user_id = session["user_id"]

    order = db.execute(
        "SELECT id, source_type, requester_id, status FROM orders WHERE id = ?",
        (order_id,),
    ).fetchone()

    if order is None or order["source_type"] != SOURCE_BROADCAST:
        flash("Pesanan Menu Siaran tidak ditemukan.", "error")
        return redirect(url_for("broadcast.feed"))

    if order["requester_id"] == user_id:
        flash("Kamu tidak bisa menawar pesananmu sendiri.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    if order["status"] not in (STATUS_TERBUKA, STATUS_NEGOSIASI):
        flash("Pesanan ini sudah tidak menerima tawaran.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    existing = db.execute(
        """
        SELECT id FROM fee_offers
        WHERE order_id = ? AND runner_id = ? AND offer_status = ?
        """,
        (order_id, user_id, OFFER_PENDING),
    ).fetchone()
    if existing is not None:
        flash("Kamu sudah memiliki tawaran yang sedang menunggu persetujuan pada pesanan ini.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    offered_fee = _parse_optional_nonneg_int(request.form.get("offered_fee", ""))
    message = request.form.get("message", "").strip()

    if offered_fee is None or offered_fee <= 0:
        flash("Nominal tawaran fee harus berupa angka bulat lebih dari 0.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    if len(message) > MAX_OFFER_MESSAGE_LEN:
        flash(f"Pesan negosiasi maksimal {MAX_OFFER_MESSAGE_LEN} karakter.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    db.execute(
        """
        INSERT INTO fee_offers (order_id, runner_id, offered_fee, message, offer_status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (order_id, user_id, offered_fee, message or None, OFFER_PENDING),
    )

    if order["status"] == STATUS_TERBUKA:
        if not _change_status(order_id, STATUS_NEGOSIASI):
            db.rollback()
            flash("Gagal mengubah status pesanan ke negosiasi.", "error")
            return redirect(url_for("broadcast.detail", order_id=order_id))
    else:
        db.commit()

    flash("Tawaran fee berhasil dikirim! Menunggu persetujuan penitip.", "success")
    return redirect(url_for("broadcast.detail", order_id=order_id))


@broadcast_bp.route("/offers/<int:offer_id>/accept", methods=["POST"])
@login_required
def accept_offer(offer_id):
    """Penitip menerima satu tawaran; semua tawaran lain otomatis ditolak."""
    db = get_db()
    user_id = session["user_id"]

    offer = db.execute(
        """
        SELECT
            fo.id,
            fo.order_id,
            fo.runner_id,
            fo.offered_fee,
            fo.offer_status,
            o.source_type,
            o.requester_id,
            o.status AS order_status
        FROM fee_offers fo
        JOIN orders o ON o.id = fo.order_id
        WHERE fo.id = ?
        """,
        (offer_id,),
    ).fetchone()

    if offer is None or offer["source_type"] != SOURCE_BROADCAST:
        flash("Tawaran tidak ditemukan.", "error")
        return redirect(url_for("broadcast.feed"))

    order_id = offer["order_id"]

    # Wajib verifikasi kepemilikan di backend (jangan hanya andalkan tombol HTML!)
    if offer["requester_id"] != user_id:
        flash("Hanya penitip pesanan ini yang boleh menerima tawaran.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    if offer["offer_status"] != OFFER_PENDING or offer["order_status"] not in (
        STATUS_TERBUKA,
        STATUS_NEGOSIASI,
    ):
        flash("Tawaran ini sudah diproses atau pesanan tidak lagi terbuka.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    pin = _generate_pin()
    db.execute(
        "UPDATE fee_offers SET offer_status = ? WHERE id = ?",
        (OFFER_ACCEPTED, offer_id),
    )
    # Aturan "1 pesanan = maksimal 1 agen": tolak otomatis tawaran pending lainnya
    db.execute(
        """
        UPDATE fee_offers
        SET offer_status = ?
        WHERE order_id = ? AND id != ? AND offer_status = ?
        """,
        (OFFER_REJECTED, order_id, offer_id, OFFER_PENDING),
    )
    db.execute(
        """
        UPDATE orders
        SET runner_id = ?, agreed_fee = ?, handshake_pin = ?
        WHERE id = ?
        """,
        (offer["runner_id"], int(offer["offered_fee"]), pin, order_id),
    )

    if not _change_status(order_id, STATUS_DISETUJUI):
        db.rollback()
        flash("Gagal menyetujui pesanan.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    flash("Tawaran diterima! Tawaran lain otomatis ditolak dan PIN serah-terima telah dibuat.", "success")
    return redirect(_orders_detail_url(order_id, fallback_endpoint="broadcast.detail"))


@broadcast_bp.route("/offers/<int:offer_id>/reject", methods=["POST"])
@login_required
def reject_offer(offer_id):
    """Penitip menolak satu tawaran; jika habis, status kembali ke `terbuka`."""
    db = get_db()
    user_id = session["user_id"]

    offer = db.execute(
        """
        SELECT
            fo.id,
            fo.order_id,
            fo.offer_status,
            o.source_type,
            o.requester_id,
            o.status AS order_status
        FROM fee_offers fo
        JOIN orders o ON o.id = fo.order_id
        WHERE fo.id = ?
        """,
        (offer_id,),
    ).fetchone()

    if offer is None or offer["source_type"] != SOURCE_BROADCAST:
        flash("Tawaran tidak ditemukan.", "error")
        return redirect(url_for("broadcast.feed"))

    order_id = offer["order_id"]

    if offer["requester_id"] != user_id:
        flash("Hanya penitip pesanan ini yang boleh menolak tawaran.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    if offer["offer_status"] != OFFER_PENDING:
        flash("Tawaran ini sudah diproses sebelumnya.", "error")
        return redirect(url_for("broadcast.detail", order_id=order_id))

    db.execute(
        "UPDATE fee_offers SET offer_status = ? WHERE id = ?",
        (OFFER_REJECTED, offer_id),
    )

    remaining = db.execute(
        "SELECT COUNT(*) FROM fee_offers WHERE order_id = ? AND offer_status = ?",
        (order_id, OFFER_PENDING),
    ).fetchone()[0]

    if remaining == 0 and offer["order_status"] == STATUS_NEGOSIASI:
        if not _change_status(order_id, STATUS_TERBUKA):
            db.rollback()
            flash("Gagal mengembalikan status pesanan ke Terbuka.", "error")
            return redirect(url_for("broadcast.detail", order_id=order_id))
    else:
        db.commit()

    flash("Tawaran ditolak.", "success")
    return redirect(url_for("broadcast.detail", order_id=order_id))
