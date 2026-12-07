// Satu pratinjau per halaman. Form mengambil pilihan saat ini, detail memakai data pesanan.
(() => {
  const panel = document.querySelector('[data-rute]');
  const form = panel.closest('form');
  const kantin = form?.elements.namedItem('canteen_id');
  const lokasi = form?.elements.namedItem('pickup_location');
  const frame = panel.querySelector('iframe');
  const campus = 'Universitas Indonesia, Depok';

  function tampilkan() {
    const asal = kantin?.selectedOptions[0]?.dataset.area || panel.dataset.asal;
    const tujuan = lokasi?.selectedOptions[0]?.dataset.area || panel.dataset.tujuan;
    const lengkap = Boolean(asal && tujuan);
    const adaRute = lengkap && asal !== tujuan;
    const origin = lengkap ? asal + ', ' + campus : campus;
    const destination = tujuan + ', ' + campus;
    const embed = new URL('https://maps.google.com/maps');
    embed.search = new URLSearchParams(!adaRute
      ? {q: origin, output: 'embed', hl: 'id', z: lengkap ? 16 : 15}
      : {saddr: origin, daddr: destination, dirflg: 'w', output: 'embed', hl: 'id'});
    const link = new URL(!adaRute ? 'https://www.google.com/maps/search/' : 'https://www.google.com/maps/dir/');
    link.search = new URLSearchParams(!adaRute
      ? {api: 1, query: origin}
      : {api: 1, origin, destination, travelmode: 'walking'});
    panel.querySelector('[data-ringkasan]').textContent = !lengkap
      ? 'Pilih kantin dan area serah-terima untuk melihat rute.'
      : !adaRute
      ? 'Kantin dan tujuan berada di area ' + asal + '.'
      : asal + ' → ' + tujuan + ' · Jalan kaki antar-area';
    panel.querySelector('[data-navigasi]').href = link.href;
    if (frame.src !== embed.href) frame.src = embed.href;
  }

  kantin?.addEventListener('change', tampilkan);
  lokasi?.addEventListener('change', tampilkan);
  tampilkan();
})();
