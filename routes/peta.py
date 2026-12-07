"""Peta area kantin berdasarkan nama lokasi di kampus UI Depok."""
from urllib.parse import urlencode

from flask import Blueprint, abort, render_template, request

from database import get_db

peta_bp = Blueprint("peta", __name__, url_prefix="/peta")

AREA_NAMES = {
    "FEB": "Fakultas Ekonomi dan Bisnis",
    "FIB": "Fakultas Ilmu Pengetahuan Budaya",
    "FISIP": "Fakultas Ilmu Sosial dan Ilmu Politik",
    "FH": "Fakultas Hukum",
    "FMIPA": "Fakultas Matematika dan Ilmu Pengetahuan Alam",
    "FT": "Fakultas Teknik",
    "Fasilkom": "Fakultas Ilmu Komputer",
    "Vokasi": "Program Pendidikan Vokasi",
    "RIK": "Rumpun Ilmu Kesehatan",
    "FPsi": "Fakultas Psikologi",
    "FIA": "Fakultas Ilmu Administrasi",
    "FK": "Fakultas Kedokteran",
    "FKG": "Fakultas Kedokteran Gigi",
    "FIK": "Fakultas Ilmu Keperawatan",
    "FF": "Fakultas Farmasi",
    "FKM": "Fakultas Kesehatan Masyarakat",
    "Perpusat": "Perpustakaan Pusat",
}


# Gedung baru FIA di Jl. Prof. Dr. Nugroho Notosusanto, dan halte Bikun Program Vokasi.
MAP_POINTS = {
    AREA_NAMES["FIA"]: "-6.3663552,106.8256698",
    AREA_NAMES["Vokasi"]: "-6.3659523,106.8218006",
}


@peta_bp.app_template_global()
def map_points():
    return MAP_POINTS


@peta_bp.app_template_filter("area_peta")
def area_peta(fakultas, nama=""):
    """Nama area kampus yang dipakai bersama oleh peta lokasi dan rute."""
    if nama == "Kantin Fasilkom Lama (BALGEBUN)":
        return "Gedung Lama Fakultas Ilmu Komputer"
    return AREA_NAMES.get(fakultas, fakultas)


@peta_bp.get("/")
def index():
    """Tampilkan area pilihan dan tautan pencarian nama kantin."""
    canteens = get_db().execute(
        "SELECT id, nama_kantin, fakultas, jam_buka FROM canteens ORDER BY nama_kantin"
    ).fetchall()
    selected_id = request.args.get("kantin")
    selected = next((c for c in canteens if str(c["id"]) == selected_id), None)
    if selected_id is not None and selected is None:
        abort(404)
    if not canteens:
        return render_template("peta.html", canteens=canteens)
    selected = selected or canteens[0]
    area = area_peta(selected["fakultas"], selected["nama_kantin"])
    campus = "Universitas Indonesia, Depok"
    embed = "https://maps.google.com/maps?" + urlencode({
        "q": MAP_POINTS.get(area, f"{area}, {campus}"), "output": "embed", "hl": "id", "z": 16,
    })
    name = selected["nama_kantin"]
    search = "https://www.google.com/maps/search/?" + urlencode({
        "api": 1, "query": MAP_POINTS.get(area, f"{area if selected['fakultas'] == 'Perpusat' else name}, {campus}"),
    })
    return render_template("peta.html", canteens=canteens, selected=selected,
                           area=area, embed=embed, search=search)


@peta_bp.get("/rute.svg")
def rute_motor():
    from services.rute_motor import kampus, preview

    asal, tujuan = request.args.get("asal"), request.args.get("tujuan")
    canteens = []
    if not any(name in kampus()["areas"] for name in (asal, tujuan)):
        rows = get_db().execute("SELECT fakultas, nama_kantin FROM canteens ORDER BY nama_kantin")
        canteens = [area_peta(*row) for row in rows]
    body = render_template("peta_motor.svg", map=kampus(),
                           **preview(asal, tujuan, canteens))
    return body, 200, {"Content-Type": "image/svg+xml", "Cache-Control": "public, max-age=3600"}
