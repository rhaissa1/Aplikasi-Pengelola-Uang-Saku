import json
import os
import csv
import random
import subprocess
import shutil
from datetime import datetime
from decimal import Decimal, InvalidOperation, getcontext

# Aktifkan suara (jika terminal/sistem mendukung)
SOUND_ENABLED = True

getcontext().prec = 28

DATA_FILE = "data.json"

# Gunakan Decimal untuk keakuratan uang
saldo = Decimal("0.00")
transaksi = []


def format_rp(amount: Decimal) -> str:
    # tampilkan dengan pemisah ribuan dan dua desimal
    try:
        amt = amount.quantize(Decimal("0.01"))
    except Exception:
        amt = Decimal(str(amount))
    return f"Rp {amt:,.2f}"


def parse_decimal(s: str) -> Decimal:
    try:
        # strip tanda koma ribuan jika pengguna memasukkan
        norm = s.replace(",", "")
        return Decimal(norm)
    except (InvalidOperation, AttributeError):
        raise


def tipe_emoji(tipe: str) -> str:
    if tipe == 'pemasukan':
        return '💰'
    if tipe == 'pengeluaran':
        return '💸'
    return '🔖'


def print_transactions_table(items, title: str = None):
    # Siapkan baris dan lebar kolom
    rows = []
    for t in items:
        waktu = t.get('waktu', '')
        tipe = t.get('tipe', '')
        emoji = tipe_emoji(tipe)
        tipe_str = f"{emoji} {tipe.title()}"
        jumlah = format_rp(t['jumlah']) if 'jumlah' in t else ''
        desc = t.get('deskripsi', '')
        rows.append((waktu, tipe_str, jumlah, desc))

    # Hitung lebar kolom
    waktu_w = max([len(r[0]) for r in rows] + [5])
    tipe_w = max([len(r[1]) for r in rows] + [4])
    jumlah_w = max([len(r[2]) for r in rows] + [6])
    desc_w = max([len(r[3]) for r in rows] + [8])

    if title:
        print(f"=== {title} ===")

    # Header
    header = f"{'Waktu'.ljust(waktu_w)} | {'Tipe'.ljust(tipe_w)} | {'Jumlah'.rjust(jumlah_w)} | {'Deskripsi'.ljust(desc_w)}"
    sep = '-' * len(header)
    print(header)
    print(sep)

    if not rows:
        print("(Tidak ada transaksi)")
        print(sep)
        return

    for r in rows:
        print(f"{r[0].ljust(waktu_w)} | {r[1].ljust(tipe_w)} | {r[2].rjust(jumlah_w)} | {r[3].ljust(desc_w)}")
    print(sep)



def play_sound(kind: str = 'ding'):
    """Coba mainkan suara. Fallback ke bel terminal jika tidak ada utilitas audio."""
    if not SOUND_ENABLED:
        return
    # Windows
    if os.name == 'nt':
        try:
            import winsound
            if kind == 'milestone':
                winsound.Beep(1000, 300)
            else:
                winsound.Beep(750, 150)
            return
        except Exception:
            pass
    # Coba beberapa utilitas umum di Linux
    candidates = [
        ("paplay", ["paplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"]),
        ("aplay", ["aplay", "/usr/share/sounds/alsa/Front_Center.wav"]),
        ("play", ["play", "-nq", "-t", "alsa", "synth", "0.1", "sin", "880"]),
        ("beep", ["beep", "-f", "880", "-l", "150"]),
    ]
    for exe, args in candidates:
        if shutil.which(exe):
            try:
                subprocess.run(args, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except Exception:
                pass
    # fallback: bel terminal
    print('\a', end='')


def get_avatar(saldo_now: Decimal) -> str:
    # Thresholds tetap sama tetapi tidak tergantung pada daftar milestone
    if saldo_now >= Decimal("100000"):
        return "(ﾉ◕ヮ◕)ﾉ*:･ﾟ✧  (Super kaya!)"
    if saldo_now >= Decimal("10000"):
        return "(ʘ‿ʘ) (Bahagia)"
    if saldo_now >= Decimal("5000"):
        return "(ᵔᴥᵔ) (Senang)"
    if saldo_now >= Decimal("1000"):
        return "(•‿•) (Lumayan)"
    if saldo_now >= Decimal("0"):
        return "(ʘ_- ) (Waspada)"
    return "(ಥ﹏ಥ) (Nangis)"


def print_avatar_and_message(action: str, jumlah: Decimal):
    avatar = get_avatar(saldo)
    messages_pemasukan = [
        "Wah, duitnya nambah! Beli es krim dong 🍦",
        "Mantap! Simpan dulu, nanti traktir teman!",
        "Saldo naik! Saatnya senyum 😄"
    ]
    messages_pengeluaran = [
        "Wah, keluar juga ya... semoga buat mantap 😅",
        "Jangan sedih, esok akan ramai rejeki!",
        "Beli yang berguna ya, jangan boros! 💸"
    ]
    if action == "pemasukan":
        msg = random.choice(messages_pemasukan)
    else:
        msg = random.choice(messages_pengeluaran)
    print()
    print(avatar)
    print(msg)
    print()



def muat_data():
    global saldo, transaksi
    if not os.path.exists(DATA_FILE):
        saldo = Decimal("0.00")
        transaksi = []
        return
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # saldo disimpan sebagai string untuk menjaga presisi
            saldo_raw = data.get("saldo", "0")
            saldo = Decimal(str(saldo_raw))
            transaksi = data.get("transaksi", [])
            # pastikan jumlah sebagai Decimal
            for t in transaksi:
                try:
                    t['jumlah'] = Decimal(str(t.get('jumlah', '0')))
                except (TypeError, InvalidOperation):
                    t['jumlah'] = Decimal("0.00")
    except (json.JSONDecodeError, ValueError, IOError):
        print("Gagal memuat data. Menggunakan saldo 0.")
        saldo = Decimal("0.00")
        transaksi = []


def simpan_data():
    temp = DATA_FILE + ".tmp"
    try:
        # Serialisasi: konversi Decimal ke string agar aman di JSON
        data_to_save = {
            "saldo": str(saldo),
            "transaksi": [
                {
                    "tipe": t.get("tipe"),
                    "jumlah": str(t.get("jumlah")),
                    "waktu": t.get("waktu"),
                    "deskripsi": t.get("deskripsi", "")
                }
                for t in transaksi
            ]
        }
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(data_to_save, f, indent=2)
        os.replace(temp, DATA_FILE)
    except IOError:
        print("Gagal menyimpan data.")


def tambah_pemasukan():
    global saldo, transaksi
    try:
        raw = input("Masukkan jumlah pemasukan: ")
        jumlah = parse_decimal(raw)
        if jumlah <= 0:
            print("Jumlah harus lebih dari 0")
            return
    except (InvalidOperation, ValueError):
        print("Input tidak valid. Masukkan angka yang benar.")
        return

    deskripsi = input("Deskripsi (opsional): ").strip()

    saldo += jumlah
    transaksi.append({
        "tipe": "pemasukan",
        "jumlah": jumlah,
        "waktu": datetime.now().isoformat(),
        "deskripsi": deskripsi
    })
    simpan_data()
    print(f"Pemasukan sebesar {format_rp(jumlah)} berhasil ditambahkan. Saldo sekarang: {format_rp(saldo)}")
    play_sound('ding')
    print_avatar_and_message("pemasukan", jumlah)


def tambah_pengeluaran():
    global saldo, transaksi
    try:
        raw = input("Masukkan jumlah pengeluaran: ")
        jumlah = parse_decimal(raw)
        if jumlah <= 0:
            print("Jumlah harus lebih dari 0")
            return
    except (InvalidOperation, ValueError):
        print("Input tidak valid. Masukkan angka yang benar.")
        return

    if jumlah > saldo:
        print("Saldo tidak cukup. Pengeluaran gagal.")
        return

    deskripsi = input("Deskripsi (opsional): ").strip()

    saldo -= jumlah
    transaksi.append({
        "tipe": "pengeluaran",
        "jumlah": jumlah,
        "waktu": datetime.now().isoformat(),
        "deskripsi": deskripsi
    })
    simpan_data()
    print(f"Pengeluaran sebesar {format_rp(jumlah)} berhasil. Saldo sekarang: {format_rp(saldo)}")
    play_sound('ding')
    print_avatar_and_message("pengeluaran", jumlah)


def lihat_saldo():
    # Tampilkan saldo saat ini dengan format ribuan dan dua desimal
    print("=== Saldo Saat Ini ===")
    print(f"Saldo: Rp {saldo:,.2f}")
    print("======================")

def laporan():
    while True:
        print("=== Menu Laporan ===")
        print("1. Lihat rekap semua")
        print("2. Filter per tanggal (YYYY-MM-DD)")
        print("3. Ekspor CSV")
        print("4. Ringkasan bulanan")
        print("5. Kembali")
        pilihan = input("Pilih laporan: ")
        if pilihan == "1":
            laporan_semua()
        elif pilihan == "2":
            laporan_filter_tanggal()
        elif pilihan == "3":
            export_csv()
        elif pilihan == "4":
            ringkasan_bulanan()
        elif pilihan == "5":
            break
        else:
            print("Pilihan tidak valid")


def laporan_semua():
    print("=== Laporan Rekap (Semua) ===")
    total_pemasukan = sum(t['jumlah'] for t in transaksi if t['tipe'] == 'pemasukan')
    total_pengeluaran = sum(t['jumlah'] for t in transaksi if t['tipe'] == 'pengeluaran')
    print(f"Total pemasukan : {format_rp(total_pemasukan)}")
    print(f"Total pengeluaran: {format_rp(total_pengeluaran)}")
    print("")
    print_transactions_table(transaksi, "Semua Transaksi")
    print("=====================")


def laporan_filter_tanggal():
    print("=== Filter Laporan per Tanggal ===")
    start = input("Tanggal mulai (YYYY-MM-DD): ").strip()
    end = input("Tanggal akhir  (YYYY-MM-DD): ").strip()
    try:
        start_d = datetime.fromisoformat(start).date()
        end_d = datetime.fromisoformat(end).date()
    except Exception:
        print("Format tanggal tidak valid.")
        return
    filtered = []
    for t in transaksi:
        try:
            t_dt = datetime.fromisoformat(t['waktu']).date()
        except Exception:
            continue
        if start_d <= t_dt <= end_d:
            filtered.append(t)
    print(f"Menampilkan transaksi dari {start} sampai {end} ({len(filtered)} item)")
    if not filtered:
        print("(Tidak ada transaksi)")
        return
    print_transactions_table(filtered, f"Transaksi {start} sampai {end}")


def export_csv():
    csv_file = "laporan.csv"
    try:
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["waktu", "tipe", "jumlah", "deskripsi"])
            for t in transaksi:
                writer.writerow([t.get('waktu', ''), t.get('tipe', ''), str(t.get('jumlah', '0')), t.get('deskripsi', '')])
        print(f"Ekspor berhasil: {csv_file}")
    except IOError:
        print("Gagal menulis file CSV.")


def ringkasan_bulanan():
    print("=== Ringkasan Bulanan ===")
    per_bulan = {}
    for t in transaksi:
        try:
            dt = datetime.fromisoformat(t['waktu'])
        except Exception:
            continue
        key = dt.strftime("%Y-%m")
        if key not in per_bulan:
            per_bulan[key] = {"pemasukan": Decimal("0.00"), "pengeluaran": Decimal("0.00")}
        per_bulan[key]["pemasukan" if t['tipe']=='pemasukan' else "pengeluaran"] += t['jumlah']
    if not per_bulan:
        print("(Belum ada transaksi)")
        return
    # tampilkan urut berdasarkan bulan
    for key in sorted(per_bulan.keys()):
        p = per_bulan[key]
        net = p['pemasukan'] - p['pengeluaran']
        trend = '📈' if net >= 0 else '📉'
        print(f"{key} {trend} | Pemasukan: {format_rp(p['pemasukan'])} | Pengeluaran: {format_rp(p['pengeluaran'])} | Net: {format_rp(net)}")
    print("=========================")
def menu():
    print("=== Aplikasi Pengelola Uang Saku ===")
    print("1. Tambah pemasukan")
    print("2. Tambah pengeluaran")
    print("3. Lihat saldo")
    print("4. Laporan")
    print("5. Keluar")

muat_data()

while True:
    menu()
    pilihan = input("Pilih menu: ")

    if pilihan == "1":
        tambah_pemasukan()
    elif pilihan == "2":
        tambah_pengeluaran()
    elif pilihan == "3":
        lihat_saldo()
    elif pilihan == "4":
        laporan()
    elif pilihan == "5":
        print("Terima kasih!")
        break
    else:
        print("Pilihan tidak valid")