// Membuka dan menutup menu di layar HP
document.getElementById("tombol-menu").addEventListener("click", function () {
  document.getElementById("menu").classList.toggle("buka");
});

// Tanggal check-out minimal satu hari setelah check-in
var checkin = document.getElementById("checkin");
var checkout = document.getElementById("checkout");
if (checkin && checkout) {
  checkin.addEventListener("change", function () {
    var besok = new Date(checkin.value);
    besok.setDate(besok.getDate() + 1);
    checkout.min = besok.toISOString().slice(0, 10);
  });
}

// Konfirmasi sebelum admin menghapus data
document.querySelectorAll(".form-hapus").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Hapus pemesanan ini?")) event.preventDefault();
  });
});
