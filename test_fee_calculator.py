import unittest
from fee_calculator import hitung_rekomendasi_fee, cek_batas_cod


class TestFeeCalculator(unittest.TestCase):
    def test_fee_normal(self):
        # 2000 (dasar) + 2000 (2km) + 1500 (5% dari 30.000) = 5500
        self.assertEqual(hitung_rekomendasi_fee(30000, 2), 5500)

    def test_fee_input_negatif(self):
        with self.assertRaises(ValueError):
            hitung_rekomendasi_fee(-1000, 1)

    def test_cod_di_bawah_batas(self):
        hasil = cek_batas_cod(30000)
        self.assertTrue(hasil["boleh_cod"])

    def test_cod_pas_batas(self):
        hasil = cek_batas_cod(50000)
        self.assertTrue(hasil["boleh_cod"])

    def test_cod_melebihi_batas(self):
        hasil = cek_batas_cod(75000)
        self.assertFalse(hasil["boleh_cod"])


if __name__ == "__main__":
    unittest.main()