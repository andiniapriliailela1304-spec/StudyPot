import qrcode
from pathlib import Path


def generate_seat_qr(qr_token: str, seat_id: int):
    """
    Membuat QR Code berdasarkan token unik kursi.
    """

    # Folder untuk menyimpan gambar QR Code
    qr_folder = Path(__file__).resolve().parents[1] / "static" / "qrcodes"
    qr_folder.mkdir(parents=True, exist_ok=True)

    # Membuat QR Code
    qr = qrcode.QRCode(
        version=1,
        box_size=10,
        border=4
    )

    qr.add_data(qr_token)
    qr.make(fit=True)

    # Menghasilkan gambar QR
    image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    # Menyimpan gambar
    file_path = qr_folder / f"seat_{seat_id}.png"
    image.save(file_path)

    return str(file_path)
