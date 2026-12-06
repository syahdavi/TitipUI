# Batas maksimal total belanja agar masih boleh COD (contoh: Rp50.000)
MAX_COD_AMOUNT = 50000


def hitung_rekomendasi_fee(total_harga, jarak_km=1):
    """Menghitung rekomendasi fee jastip berdasarkan harga dan jarak."""
    if total_harga < 0 or jarak_km < 0:
        raise ValueError("Harga dan jarak tidak boleh negatif.")

    fee_dasar = 2000
    fee_jarak = int(jarak_km * 1000)
    fee_persen = int(total_harga * 0.05)  # 5% dari total belanja

    return fee_dasar + fee_jarak + fee_persen


def cek_batas_cod(total_harga):
    """Mengecek apakah total belanja masih memenuhi syarat COD."""
    if total_harga < 0:
        raise ValueError("Total harga tidak boleh negatif.")

    boleh_cod = total_harga <= MAX_COD_AMOUNT
    return {
        "boleh_cod": boleh_cod,
        "batas_cod": MAX_COD_AMOUNT,
        "pesan": "Bisa COD" if boleh_cod else f"Melebihi batas COD (maksimal Rp{MAX_COD_AMOUNT:,})",
    }


if __name__ == "__main__":
    print("Contoh fee (belanja 30rb, jarak 2km):", hitung_rekomendasi_fee(30000, 2))
    print("Cek COD 30rb:", cek_batas_cod(30000))
    print("Cek COD 75rb:", cek_batas_cod(75000))