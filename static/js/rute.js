// Satu pratinjau per halaman. Form mengambil pilihan saat ini, detail memakai data pesanan.
(() => {
  const panel = document.querySelector('[data-rute]');
  const form = panel.closest('form');
  const kantin = form?.elements.namedItem('canteen_id');
  const lokasi = form?.elements.namedItem('pickup_location');
  const frame = panel.querySelector('iframe');
  const campus = ', Universitas Indonesia, Depok';

  function tampilkan() {
    const asal = kantin?.selectedOptions[0]?.dataset.area || panel.dataset.asal;
    const tujuan = lokasi?.selectedOptions[0]?.dataset.area || panel.dataset.tujuan;
    if (!asal || !tujuan) {
      panel.hidden = true;
      frame.removeAttribute('src');
      return;
    }
    const origin = asal + campus;
    const destination = tujuan + campus;
    const same = asal === tujuan;
    const embed = new URL('https://maps.google.com/maps');
    embed.search = new URLSearchParams(same
      ? {q: origin, output: 'embed', hl: 'id'}
      : {saddr: origin, daddr: destination, dirflg: 'w', output: 'embed', hl: 'id'});
    const link = new URL(same ? 'https://www.google.com/maps/search/' : 'https://www.google.com/maps/dir/');
    link.search = new URLSearchParams(same
      ? {api: 1, query: origin}
      : {api: 1, origin, destination, travelmode: 'walking'});
    panel.querySelector('[data-ringkasan]').textContent = same
      ? 'Kantin dan tujuan berada di area ' + asal + '.'
      : asal + ' → ' + tujuan + ' · Jalan kaki antar-area';
    panel.querySelector('[data-navigasi]').href = link.href;
    frame.src = embed.href;
    panel.hidden = false;
  }

  kantin?.addEventListener('change', tampilkan);
  lokasi?.addEventListener('change', tampilkan);
  tampilkan();
})();
