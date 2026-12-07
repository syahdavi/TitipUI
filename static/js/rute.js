// Satu pratinjau per halaman. Form mengambil pilihan saat ini, detail memakai data pesanan.
(() => {
  const panel = document.querySelector('[data-rute]');
  const form = panel.closest('form');
  const kantin = form?.elements.namedItem('canteen_id');
  const lokasi = form?.elements.namedItem('pickup_location');
  const image = panel.querySelector('img');
  const koordinat = JSON.parse(panel.dataset.koordinat);
  const campus = 'Universitas Indonesia, Depok';

  function tampilkan() {
    const pilihan = kantin?.selectedOptions[0];
    const asal = kantin ? (pilihan?.dataset.area || '') : panel.dataset.asal;
    const tujuan = lokasi?.selectedOptions[0]?.dataset.area || panel.dataset.tujuan;
    const lengkap = Boolean(asal && tujuan);
    const adaRute = lengkap && asal !== tujuan;
    const origin = koordinat[asal] || (asal ? asal + ', ' + campus : campus);
    const destination = koordinat[tujuan] || tujuan + ', ' + campus;
    const map = new URL(panel.dataset.peta, window.location.origin);
    map.search = new URLSearchParams({asal, tujuan, v: '3'});
    const link = new URL(!adaRute ? 'https://www.google.com/maps/search/' : 'https://www.google.com/maps/dir/');
    link.search = new URLSearchParams(!adaRute
      ? {api: 1, query: koordinat[asal] || (pilihan?.value ? pilihan.textContent.trim() + ', ' + campus : origin)}
      : {api: 1, origin, destination, travelmode: 'two-wheeler'});
    const ringkasan = panel.querySelector('[data-ringkasan]');
    if (panel.hasAttribute('data-filter-kantin')) {
      ringkasan.textContent = pilihan?.value ? pilihan.textContent.trim() : 'Semua kantin UI';
    } else {
      ringkasan.textContent = !lengkap
      ? 'Pilih kantin dan area serah-terima untuk melihat rute.'
      : !adaRute
      ? 'Kantin dan tujuan berada di area ' + asal + '.'
      : asal + ' → ' + tujuan;
    }
    panel.querySelector('[data-navigasi]').href = link.href;
    if (image.src !== map.href) image.src = map.href;
  }

  kantin?.addEventListener('change', tampilkan);
  lokasi?.addEventListener('change', tampilkan);
  tampilkan();
})();
