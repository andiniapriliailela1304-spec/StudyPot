[Reading 222 lines from start (total: 222 lines, 0 remaining)]


const params = new URLSearchParams(window.location.search);
const placeId = params.get("id");

const loading = document.getElementById("loading");
const errorMessage = document.getElementById("errorMessage");
const placeContent = document.getElementById("placeContent");

function safeText(value) {
    return String(value ?? "-").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function formatFacilities(value) {
    if (Array.isArray(value)) return value;

    if (typeof value === "string") {
        try {
            const parsed = JSON.parse(value);
            if (Array.isArray(parsed)) return parsed;
        } catch {
            return value.split(",").map(item => item.trim()).filter(Boolean);
        }
    }

    return [];
}

function formatStatus(status) {
    return String(status || "").toLowerCase();
}

function showError(message) {
    loading.hidden = true;
    errorMessage.hidden = false;
    errorMessage.textContent = message;
}

async function loadPlaceDetail() {
    if (!placeId || !/^\d+$/.test(placeId)) {
        showError("ID tempat belajar tidak valid.");
        return;
    }

    try {
        const [place, seats] = await Promise.all([
            apiRequest(`/places/${placeId}`, {
                method: "GET"
            }),
            apiRequest(`/places/${placeId}/seats`, {
                method: "GET"
            })
        ]);

        renderPlace(place);
        renderSeats(seats);

        loading.hidden = true;
        placeContent.hidden = false;

    } catch (error) {
        showError(
            "Gagal memuat informasi tempat: " + error.message
        );
    }
}

function renderPlace(place) {
    document.title = `${place.name} - StudySpot`;

    document.getElementById("placeName").textContent =
        place.name || "Tempat Belajar";

    document.getElementById("placeCategory").textContent =
        place.category || "Tempat Belajar";

    document.getElementById("placeAddress").textContent =
        place.address || "Alamat belum tersedia";

    document.getElementById("placeDescription").textContent =
        place.description || "Belum ada deskripsi tempat.";

    document.getElementById("placeDistrict").textContent =
        place.district || "-";

    document.getElementById("placeCategoryInfo").textContent =
        place.category || "-";

    document.getElementById("placeAccess").textContent =
        place.access_type || "-";

    document.getElementById("placeTotalSeats").textContent =
        place.total_seats ?? "-";

    document.getElementById("placePhone").textContent =
        place.phone || "-";

    const website = document.getElementById("placeWebsite");

    if (place.website) {
        try {
            const url = new URL(place.website);

            if (url.protocol === "http:" || url.protocol === "https:") {
                website.innerHTML =
                    `<a href="${safeText(url.href)}" target="_blank" rel="noopener noreferrer">Kunjungi Website</a>`;
            } else {
                website.textContent = "Tidak tersedia";
            }
        } catch {
            website.textContent = "Tidak tersedia";
        }
    } else {
        website.textContent = "-";
    }

    const verification = document.getElementById("verificationStatus");

    verification.textContent =
        place.verification_status === "verified"
            ? "Terverifikasi"
            : "Belum Terverifikasi";

    const facilities = formatFacilities(place.facilities);

    document.getElementById("facilityList").innerHTML =
        facilities.length
            ? facilities.map(item =>
                `<span class="facility-item">${safeText(item)}</span>`
            ).join("")
            : "Belum ada informasi fasilitas.";
}

function renderSeats(seats) {
    const seatList = Array.isArray(seats) ? seats : [];

    const available = seatList.filter(seat =>
        formatStatus(seat.status) === "available"
    );

    const occupied = seatList.filter(seat =>
        formatStatus(seat.status) === "occupied"
    );

    document.getElementById("availableSeats").textContent =
        available.length;

    document.getElementById("occupiedSeats").textContent =
        occupied.length;

    document.getElementById("totalSeats").textContent =
        seatList.length;

    const grid = document.getElementById("seatGrid");

    if (!seatList.length) {
        grid.innerHTML = `
            <div class="detail-message">
                Belum ada data kursi untuk tempat ini.
            </div>
        `;
        return;
    }

    grid.innerHTML = seatList.map(seat => {
        const isAvailable =
            formatStatus(seat.status) === "available";

        const statusClass = isAvailable ? "available" : "occupied";

        const statusLabel = isAvailable ? "Tersedia" : "Tidak tersedia";

        return `
            <div class="seat-item ${statusClass}">
                <span>${safeText(seat.seat_number)}</span>
                <small>${statusLabel}</small>
            </div>
        `;
    }).join("");
}

loadPlaceDetail();

// Monitoring real-time status kursi melalui Socket.IO.
const socketEndpoint = typeof SOCKET_URL !== "undefined" ? SOCKET_URL : "";
const realtimeStatus = document.getElementById("realtimeStatus");

if (typeof io !== "undefined" && socketEndpoint) {
    const socket = io(socketEndpoint, {
        transports: ["websocket", "polling"]
    });

    socket.on("connect", () => {
        if (realtimeStatus) {
            realtimeStatus.innerHTML =
                '<span class="realtime-indicator"></span> Terhubung real-time';
        }
        socket.emit("join_place", Number(placeId));
    });

    socket.on("disconnect", () => {
        if (realtimeStatus) {
            realtimeStatus.innerHTML =
                '<span class="realtime-indicator"></span> Koneksi terputus';
        }
    });

    socket.on("live_update", snapshot => {
        if (Number(snapshot.place_id) !== Number(placeId)) return;
        renderSeats(snapshot.seats);
    });

    socket.on("seat_update", update => {
        if (Number(update.place_id) !== Number(placeId)) return;
        renderSeats(update.seats);
    });
}

[executed on device: dini-maniss (82c7e5a4-f0ac-4369-8cbf-55f2e54431d6)]