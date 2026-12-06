"""Blueprint profil, reputasi, dan rating/ulasan (Anggota 1 — CP3 & CP4)."""

from datetime import datetime
import sqlite3
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.routing import BuildError

from constants import STATUS_SELESAI
from database import get_db
from helpers import login_required
from services.trust import get_user_stats

profile_bp = Blueprint("profile", __name__)

MAX_COMMENT_LENGTH = 200
RATING_LABELS = {
    1: "1/5 — Kurang Puas",
    2: "2/5 — Cukup",
    3: "3/5 — Baik",
    4: "4/5 — Puas",
    5: "5/5 — Sangat Puas",
}

BULAN_ID = (
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
)


def _format_tanggal_id(timestamp_str):
    """Ubah string timestamp SQLite (`YYYY-MM-DD HH:MM:SS`) ke format `6 Des 2026`."""
    if not timestamp_str:
        return "-"
    raw = str(timestamp_str).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw[:19], fmt)
            return f"{dt.day} {BULAN_ID[dt.month]} {dt.year}"
        except ValueError:
            continue
    return raw


def _get_initials(nama):
    """Ambil maksimal 2 huruf inisial kapital dari nama pengguna."""
    parts = [part for part in str(nama).strip().split() if part]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _badge_style(badge_text):
    """Kembalikan class Tailwind yang sesuai dengan jenis Trust Badge."""
    if "Hati-hati" in badge_text:
        return "bg-rose-50 border-rose-300 text-rose-800"
    if "Terpercaya" in badge_text:
        return "bg-makara-soft border-makara text-navy"
    if "Aktif" in badge_text:
        return "bg-emerald-50 border-emerald-300 text-emerald-800"
    return "bg-canvas border-line text-ink-muted"


def _render_user_profile(user_id):
    """Ambil data reputasi & 5 ulasan terbaru lalu render halaman profil.

    Demi privasi, query secara eksplisit TIDAK mengambil kolom `no_wa`
    maupun `password_hash`.
    """
    db = get_db()
    profile_user = db.execute(
        """
        SELECT id, nama, fakultas, cancel_count, created_at
        FROM users
        WHERE id = ?
        """,
        (user_id,),
    ).fetchone()

    if profile_user is None:
        return (
            render_template(
                "placeholder.html",
                page_title="Pengguna Tidak Ditemukan",
                owner="Profil",
                description=f"Akun dengan ID #{user_id} tidak ditemukan di sistem TitipUI.",
            ),
            404,
        )

    stats = get_user_stats(user_id)

    review_count = db.execute(
        "SELECT COUNT(*) FROM reviews WHERE reviewee_id = ?",
        (user_id,),
    ).fetchone()[0]

    completed_as_requester = db.execute(
        "SELECT COUNT(*) FROM orders WHERE status = ? AND requester_id = ?",
        (STATUS_SELESAI, user_id),
    ).fetchone()[0]

    completed_as_runner = db.execute(
        "SELECT COUNT(*) FROM orders WHERE status = ? AND runner_id = ?",
        (STATUS_SELESAI, user_id),
    ).fetchone()[0]

    total_tracked = stats["completed_count"] + stats["cancel_count"]
    completion_rate = (
        round((stats["completed_count"] / total_tracked) * 100)
        if total_tracked > 0
        else None
    )

    recent_rows = db.execute(
        """
        SELECT
            r.id,
            r.rating,
            r.comment,
            r.created_at,
            r.reviewer_id,
            u.nama AS reviewer_nama,
            u.fakultas AS reviewer_fakultas,
            o.runner_id AS order_runner_id
        FROM reviews r
        JOIN users u ON u.id = r.reviewer_id
        JOIN orders o ON o.id = r.order_id
        WHERE r.reviewee_id = ?
        ORDER BY r.created_at DESC, r.id DESC
        LIMIT 5
        """,
        (user_id,),
    ).fetchall()

    recent_reviews = [
        {
            "reviewer_id": row["reviewer_id"],
            "reviewer_nama": row["reviewer_nama"],
            "reviewer_fakultas": row["reviewer_fakultas"],
            "role_label": (
                "Sebagai Agen"
                if row["order_runner_id"] == user_id
                else "Sebagai Penitip"
            ),
            "rating": int(row["rating"]),
            "comment": (row["comment"] or "").strip(),
            "tanggal": _format_tanggal_id(row["created_at"]),
        }
        for row in recent_rows
    ]

    is_own_profile = session.get("user_id") == user_id

    return render_template(
        "profile/profile.html",
        profile_user=profile_user,
        initials=_get_initials(profile_user["nama"]),
        joined_date=_format_tanggal_id(profile_user["created_at"]),
        stats=stats,
        badge_class=_badge_style(stats["badge"]),
        review_count=review_count,
        completed_as_requester=completed_as_requester,
        completed_as_runner=completed_as_runner,
        completion_rate=completion_rate,
        recent_reviews=recent_reviews,
        is_own_profile=is_own_profile,
    )


@profile_bp.route("/profile")
@login_required
def my_profile():
    """Halaman profil pengguna yang sedang login."""
    return _render_user_profile(session["user_id"])


@profile_bp.route("/profile/<int:user_id>")
def view_profile(user_id):
    """Halaman profil publik pengguna lain (tanpa nomor WhatsApp)."""
    return _render_user_profile(user_id)


def _order_return_url(order_id, fallback_endpoint="orders.my_orders", **fallback_kwargs):
    """Arahkan ke `orders.detail` jika sudah dibuat A3, atau fallback aman."""
    try:
        return url_for("orders.detail", order_id=order_id)
    except BuildError:
        return url_for(fallback_endpoint, **fallback_kwargs)


@profile_bp.route("/review/<int:order_id>", methods=["GET", "POST"])
@login_required
def review(order_id):
    """Form rating (1–5 bintang) dan ulasan singkat setelah pesanan selesai."""
    db = get_db()
    user_id = session["user_id"]

    order = db.execute(
        """
        SELECT
            o.id,
            o.requester_id,
            o.runner_id,
            o.items_desc,
            o.estimated_price,
            o.actual_price,
            o.proposed_fee,
            o.agreed_fee,
            o.pickup_location,
            o.pickup_detail,
            o.status,
            c.nama_kantin,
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
        flash("Pesanan tidak ditemukan.", "error")
        return redirect(url_for("orders.my_orders"))

    if order["status"] != STATUS_SELESAI:
        flash("Ulasan hanya bisa diberikan setelah pesanan berstatus Selesai.", "error")
        return redirect(_order_return_url(order_id))

    if order["runner_id"] is None or user_id not in (order["requester_id"], order["runner_id"]):
        flash("Kamu tidak berhak memberi ulasan untuk pesanan ini.", "error")
        return redirect(url_for("orders.my_orders"))

    existing_review = db.execute(
        "SELECT id FROM reviews WHERE order_id = ? AND reviewer_id = ?",
        (order_id, user_id),
    ).fetchone()
    if existing_review is not None:
        flash("Kamu sudah pernah memberi ulasan untuk pesanan ini.", "error")
        return redirect(_order_return_url(order_id))

    # Tentukan pihak lawan yang akan dinilai
    is_requester = user_id == order["requester_id"]
    if is_requester:
        reviewee_id = order["runner_id"]
        partner_nama = order["runner_nama"]
        partner_fakultas = order["runner_fakultas"]
        partner_role = "Agen"
        question_text = "Seberapa puas Anda dengan layanan agen ini?"
    else:
        reviewee_id = order["requester_id"]
        partner_nama = order["requester_nama"]
        partner_fakultas = order["requester_fakultas"]
        partner_role = "Penitip"
        question_text = "Seberapa puas Anda bertransaksi dengan penitip ini?"

    harga_makanan = (
        order["actual_price"]
        if order["actual_price"] is not None
        else order["estimated_price"]
    )
    fee_akhir = order["agreed_fee"] if order["agreed_fee"] is not None else (order["proposed_fee"] or 0)
    total_cod = int(harga_makanan) + int(fee_akhir)

    selected_rating = 5
    comment = ""
    error = None

    if request.method == "POST":
        raw_rating = request.form.get("rating", "").strip()
        comment = request.form.get("comment", "").strip()

        try:
            parsed_rating = int(raw_rating)
        except ValueError:
            parsed_rating = 0

        if parsed_rating < 1 or parsed_rating > 5:
            error = "Silakan pilih rating antara 1 sampai 5 bintang."
        elif len(comment) > MAX_COMMENT_LENGTH:
            selected_rating = parsed_rating
            error = f"Komentar maksimal {MAX_COMMENT_LENGTH} karakter."
        else:
            try:
                db.execute(
                    """
                    INSERT INTO reviews (order_id, reviewer_id, reviewee_id, rating, comment)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (order_id, user_id, reviewee_id, parsed_rating, comment or None),
                )
                db.commit()
            except sqlite3.IntegrityError:
                flash("Kamu sudah pernah memberi ulasan untuk pesanan ini.", "error")
                return redirect(_order_return_url(order_id))

            flash(f"Terima kasih! Ulasanmu untuk {partner_nama} berhasil disimpan.", "success")
            return redirect(
                _order_return_url(
                    order_id,
                    fallback_endpoint="profile.view_profile",
                    user_id=reviewee_id,
                )
            )

    return render_template(
        "profile/review.html",
        order=order,
        partner_id=reviewee_id,
        partner_nama=partner_nama,
        partner_fakultas=partner_fakultas,
        partner_role=partner_role,
        question_text=question_text,
        total_cod=total_cod,
        selected_rating=selected_rating,
        rating_labels=RATING_LABELS,
        comment=comment,
        max_comment_len=MAX_COMMENT_LENGTH,
        error=error,
        back_url=_order_return_url(order_id),
    )
