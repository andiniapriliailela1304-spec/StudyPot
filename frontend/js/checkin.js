const camera = document.getElementById("camera");
const placeholder = document.getElementById("cameraPlaceholder");

const startButton = document.getElementById("startCamera");
const stopButton = document.getElementById("stopCamera");

const message = document.getElementById("message");
const sessionContent = document.getElementById("sessionContent");
const sessionActions = document.getElementById("sessionActions");

const extendButton = document.getElementById("extendButton");
const checkoutButton = document.getElementById("checkoutButton");

let cameraStream = null;
let scanning = false;
let detector = null;
let processingQR = false;
let currentSession = null;

function showMessage(text, type = "success") {
    message.textContent = text;
    message.className = `message ${type}`;
    message.hidden = false;
}

function hideMessage() {
    message.hidden = true;
}

function escapeHTML(value) {
    return String(value ?? "-").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function formatDate(value) {
    if (!value) return "-";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return "-";

    return date.toLocaleString("id-ID");
}

function getErrorMessage(error) {
    return error?.message || "Terjadi kesalahan.";
}

// ====================================
// 1. AKTIFKAN KAMERA
// ====================================

async function startCamera() {
    hideMessage();

    if (!localStorage.getItem("access_token")) {
        window.location.href = "login.html";
        return;
    }

    if (!("BarcodeDetector" in window)) {
        showMessage(
            "Browser belum mendukung pemindaian QR otomatis. Gunakan browser berbasis Chromium terbaru.",
            "error"
        );
        return;
    }

    if (!navigator.mediaDevices?.getUserMedia) {
        showMessage(
            "Kamera tidak dapat diakses. Buka halaman melalui localhost atau HTTPS.",
            "error"
        );
        return;
    }

    try {
        detector = new BarcodeDetector({
            formats: ["qr_code"]
        });

        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: { ideal: "environment" }
            },
            audio: false
        });

        camera.srcObject = cameraStream;
        await camera.play();

        placeholder.hidden = true;
        startButton.hidden = true;
        stopButton.hidden = false;

        scanning = true;
        scanFrame();

    } catch (error) {
        stopCamera();

        showMessage(
            "Tidak dapat mengaktifkan kamera: " + getErrorMessage(error),
            "error"
        );
    }
}

// ====================================
// 2. BACA QR CODE
// ====================================

async function scanFrame() {
    if (!scanning || processingQR) return;

    try {
        if (camera.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA) {
            const codes = await detector.detect(camera);

            if (codes.length > 0) {
                const qrToken = codes[0].rawValue;

                if (qrToken) {
                    processingQR = true;
                    stopCamera();

                    await submitCheckin(qrToken);
                    return;
                }
            }
        }
    } catch (error) {
        console.error("QR scanner:", error);
    }

    if (scanning) {
        requestAnimationFrame(scanFrame);
    }
}

// ====================================
// 3. KIRIM QR TOKEN KE BACKEND
// ====================================

async function submitCheckin(qrToken) {
    try {
        const result = await apiRequest("/checkin/scan", {
            method: "POST",
            body: JSON.stringify({
                qr_token: qrToken
            })
        });

        showMessage(
            "Check-in berhasil! Sesi belajar kamu sudah dimulai.",
            "success"
        );

        await loadActiveSession();

    } catch (error) {
        showMessage(
            "Check-in gagal: " + getErrorMessage(error),
            "error"
        );
    } finally {
        processingQR = false;
    }
}

// ====================================
// 4. MATIKAN KAMERA
// ====================================

function stopCamera() {
    scanning = false;

    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }

    camera.srcObject = null;
    placeholder.hidden = false;

    startButton.hidden = false;
    stopButton.hidden = true;
}

startButton.addEventListener("click", startCamera);
stopButton.addEventListener("click", stopCamera);

// ====================================
// 5. TAMPILKAN SESI AKTIF
// ====================================


async function loadActiveSession() {
    try {
        const response = await apiRequest("/checkin/active", {
            method: "GET"
        });

        // Backend mengirim data sesi di dalam properti "data"
        const session = response.data || null;

        currentSession = session;

        const isActive = session &&
            session.status === "active";

        if (!isActive) {
            currentSession = null;

            sessionContent.innerHTML = `
                <div class="empty-session">
                    <span>◷</span>
                    <h3>Belum Ada Sesi Aktif</h3>
                    <p>Scan QR Code kursi untuk memulai sesi belajar.</p>
                </div>
            `;

            sessionActions.hidden = true;
            return;
        }

        const placeName =
            session.place_name || "Tempat Belajar";

        const seatNumber =
            session.seat_number || "-";

        sessionContent.innerHTML = `
            <span class="session-status">SESI AKTIF</span>

            <div class="session-details">
                <div>
                    <span>Tempat</span>
                    <strong>${escapeHTML(placeName)}</strong>
                </div>

                <div>
                    <span>Nomor Kursi</span>
                    <strong>${escapeHTML(seatNumber)}</strong>
                </div>

                <div>
                    <span>Mulai</span>
                    <strong>${escapeHTML(formatDate(session.checkin_time))}</strong>
                </div>

                <div>
                    <span>Berakhir</span>
                    <strong>${escapeHTML(formatDate(session.expires_at))}</strong>
                </div>
            </div>
        `;

        sessionActions.hidden = false;

    } catch (error) {
        currentSession = null;

        sessionContent.innerHTML = `
            <div class="empty-session">
                <h3>Informasi sesi belum tersedia</h3>
                <p>${escapeHTML(getErrorMessage(error))}</p>
            </div>
        `;

        sessionActions.hidden = true;
    }
}

// ====================================
// 6. PERPANJANG SESI
// ====================================

extendButton.addEventListener("click", async () => {
    if (!currentSession) return;

    extendButton.disabled = true;
    hideMessage();

    try {
        await apiRequest("/checkin/extend", {
            method: "POST"
        });

        showMessage(
            "Sesi belajar berhasil diperpanjang 3 jam.",
            "success"
        );

        await loadActiveSession();

    } catch (error) {
        showMessage(
            "Perpanjangan gagal: " + getErrorMessage(error),
            "error"
        );
    } finally {
        extendButton.disabled = false;
    }
});

// ====================================
// 7. CHECKOUT
// ====================================

checkoutButton.addEventListener("click", async () => {
    if (!currentSession) return;

    const confirmed = confirm(
        "Apakah kamu yakin ingin mengakhiri sesi belajar?"
    );

    if (!confirmed) return;

    checkoutButton.disabled = true;
    hideMessage();

    try {
        await apiRequest("/checkin/checkout", {
            method: "POST"
        });

        showMessage(
            "Sesi belajar berhasil diakhiri. Terima kasih sudah menggunakan StudySpot!",
            "success"
        );

        await loadActiveSession();

    } catch (error) {
        showMessage(
            "Checkout gagal: " + getErrorMessage(error),
            "error"
        );
    } finally {
        checkoutButton.disabled = false;
    }
});

// ====================================
// 8. INISIALISASI
// ====================================

async function initializeCheckin() {
    if (!localStorage.getItem("access_token")) {
        window.location.href = "login.html";
        return;
    }

    await loadActiveSession();
}

initializeCheckin();

window.addEventListener("beforeunload", stopCamera);

// ====================================
// 9. UPLOAD DAN BACA FOTO QR
// ====================================

const qrImageInput = document.getElementById("qrImageInput");
const uploadStatus = document.getElementById("uploadStatus");
const qrCanvas = document.getElementById("qrCanvas");

if (qrImageInput) {
    qrImageInput.addEventListener("change", async function () {
        const file = this.files[0];

        if (!file) return;

        hideMessage();

        if (!file.type.startsWith("image/")) {
            showMessage("File harus berupa gambar.", "error");
            this.value = "";
            return;
        }

        if (file.size > 10 * 1024 * 1024) {
            showMessage("Ukuran gambar maksimal 10 MB.", "error");
            this.value = "";
            return;
        }

        if (typeof jsQR !== "function") {
            showMessage(
                "Library pembaca QR belum dimuat. Periksa koneksi internet.",
                "error"
            );
            this.value = "";
            return;
        }

        if (processingQR) return;

        if (uploadStatus) {
            uploadStatus.textContent = "Sedang membaca gambar QR...";
        }

        const imageURL = URL.createObjectURL(file);
        const image = new Image();

        image.onload = async function () {
            try {
                const context = qrCanvas.getContext("2d");

                // Batasi ukuran gambar agar proses lebih ringan
                const scale = Math.min(
                    1,
                    1600 / Math.max(image.naturalWidth, image.naturalHeight)
                );

                const width = Math.max(
                    1,
                    Math.round(image.naturalWidth * scale)
                );

                const height = Math.max(
                    1,
                    Math.round(image.naturalHeight * scale)
                );

                qrCanvas.width = width;
                qrCanvas.height = height;

                context.drawImage(image, 0, 0, width, height);

                const imageData = context.getImageData(
                    0,
                    0,
                    width,
                    height
                );

                const qrCode = jsQR(
                    imageData.data,
                    width,
                    height,
                    {
                        inversionAttempts: "attemptBoth"
                    }
                );

                if (!qrCode) {
                    showMessage(
                        "QR tidak ditemukan. Gunakan foto QR yang lebih jelas.",
                        "error"
                    );

                    if (uploadStatus) {
                        uploadStatus.textContent = "QR tidak ditemukan.";
                    }

                    return;
                }

                if (!qrCode.data) {
                    showMessage("Isi QR tidak valid.", "error");
                    return;
                }

                if (uploadStatus) {
                    uploadStatus.textContent =
                        "QR ditemukan. Memproses check-in...";
                }

                processingQR = true;

                await submitCheckin(qrCode.data);

            } catch (error) {
                showMessage(
                    "Gagal membaca foto QR: " + getErrorMessage(error),
                    "error"
                );
            } finally {
                processingQR = false;
                URL.revokeObjectURL(imageURL);
                qrImageInput.value = "";

                if (uploadStatus) {
                    uploadStatus.textContent = "";
                }
            }
        };

        image.onerror = function () {
            showMessage("Gambar tidak dapat dibuka.", "error");
            URL.revokeObjectURL(imageURL);
            qrImageInput.value = "";
        };

        image.src = imageURL;
    });
}

