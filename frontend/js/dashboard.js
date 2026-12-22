
const welcomeName = document.getElementById("welcomeName");
const sidebarName = document.getElementById("sidebarName");
const pageMessage = document.getElementById("pageMessage");

let allPlaces = [];

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function showDashboardError(message) {
    pageMessage.textContent = message;
    pageMessage.className = "page-message error";
}

function hideDashboardError() {
    pageMessage.textContent = "";
    pageMessage.className = "page-message";
}

function getInitial(name) {
    return (name || "S").trim().charAt(0).toUpperCase();
}

function formatCategory(category) {
    const value = String(category || "Tempat Belajar")
        .toLowerCase();

    if (value.includes("cafe") || value.includes("kafe")) {
        return "Cafe";
    }

    if (value.includes("perpustakaan") || value.includes("library")) {
        return "Perpustakaan";
    }

    if (value.includes("coworking")) {
        return "Coworking Space";
    }

    return category || "Tempat Belajar";
}

function getRecommendationData(response) {
    if (Array.isArray(response)) return response;

    if (Array.isArray(response?.data)) return response.data;

    if (Array.isArray(response?.recommendations)) {
        return response.recommendations;
    }

    return [];
}

function getPlaceId(item) {
    return item.place_id ?? item.id;
}

function getRecommendationName(item, places) {
    if (item.name || item.place_name) {
        return item.name || item.place_name;
    }

    const place = places.find(
        p => Number(p.id) === Number(getPlaceId(item))
    );

    return place?.name || `Tempat #${getPlaceId(item)}`;
}

function getRecommendationScore(item) {
    const value = Number(
        item.score ??
        item.preference_value ??
        item.final_score ??
        item.total_score
    );

    return Number.isFinite(value) ? value : null;
}

// ========================================
// 1. AMBIL PROFIL MAHASISWA
// ========================================

async function loadProfile() {
    const user = await apiRequest("/me", {
        method: "GET"
    });

    if (user.role === "admin") {
        window.location.href = "admin-dashboard.html";
        return null;
    }

    const name = user.name || "Mahasiswa";
    const initial = getInitial(name);

    welcomeName.textContent = name;
    sidebarName.textContent = name;

    document.getElementById("sidebarAvatar").textContent = initial;
    document.getElementById("topAvatar").textContent = initial;

    localStorage.setItem("studyspot_user", JSON.stringify(user));

    return user;
}

// ========================================
// 2. AMBIL TEMPAT BELAJAR
// ========================================

async function loadPlaces() {
    const places = await apiRequest("/places", {
        method: "GET"
    });

    allPlaces = Array.isArray(places) ? places : [];

    document.getElementById("totalPlaces").textContent =
        allPlaces.length;

    await loadPlaceSeats();

    renderPlaces(allPlaces);
}

// ========================================
// 3. AMBIL KETERSEDIAAN KURSI
// ========================================

async function loadPlaceSeats() {
    let totalSeats = 0;

    const results = await Promise.all(
        allPlaces.map(async place => {
            try {
                const seats = await apiRequest(
                    `/places/${place.id}/seats`,
                    { method: "GET" }
                );

                const seatList = Array.isArray(seats) ? seats : [];

                place.seatCount = seatList.length;

                place.availableSeats = seatList.filter(seat =>
                    String(seat.status).toLowerCase() === "available"
                ).length;

                totalSeats += seatList.length;

            } catch (error) {
                place.seatCount = null;
                place.availableSeats = null;
            }
        })
    );

    document.getElementById("totalSeats").textContent =
        totalSeats;
}

// ========================================
// 4. TAMPILKAN DAFTAR TEMPAT
// ========================================

function renderPlaces(places) {
    const container = document.getElementById("placeList");

    if (!places.length) {
        container.innerHTML = `
            <div class="empty-state">
                Belum ada tempat belajar yang tersedia.
            </div>
        `;
        return;
    }

    container.innerHTML = places.map(place => {
        const category = formatCategory(place.category);

        const seatText = place.availableSeats === null
            ? "Data kursi belum tersedia"
            : `${place.availableSeats} kursi tersedia dari ${place.seatCount}`;

        return `
            <article class="place-card">
                <span class="place-category">
                    ${escapeHTML(category)}
                </span>

                <h3>${escapeHTML(place.name)}</h3>

                <p class="place-address">
                    ${escapeHTML(place.address || "Alamat belum tersedia")}
                </p>

                <div class="seat-information">
                    <span>Ketersediaan kursi</span>

                    <span class="seat-available">
                        ${escapeHTML(seatText)}
                    </span>
                </div>

                <a
                    href="detail-place.html?id=${encodeURIComponent(place.id)}"
                    class="detail-button"
                >
                    Lihat Detail
                </a>
            </article>
        `;
    }).join("");
}

// ========================================
// 5. REKOMENDASI SAW
// ========================================

async function loadRecommendations() {
    const container = document.getElementById("recommendationList");

    try {
        const response = await apiRequest("/recommendations", {
            method: "GET"
        });

        const recommendations = getRecommendationData(response);

        document.getElementById("totalRecommendations").textContent =
            recommendations.length;

        if (!recommendations.length) {
            container.innerHTML = `
                <div class="empty-state">
                    Belum ada rekomendasi SAW yang dapat ditampilkan.
                </div>
            `;
            return;
        }

        container.innerHTML = recommendations.map((item, index) => {
            const name = getRecommendationName(item, allPlaces);
            const score = getRecommendationScore(item);

            const scoreText = score === null
                ? "Belum tersedia"
                : score.toFixed(4);

            return `
                <article class="recommendation-card">
                    <span class="rank-label">
                        Peringkat #${index + 1}
                    </span>

                    <h3>${escapeHTML(name)}</h3>

                    <p class="score-caption">
                        Nilai preferensi SAW
                    </p>

                    <div class="score-value">
                        ${escapeHTML(scoreText)}
                    </div>
                </article>
            `;
        }).join("");

    } catch (error) {
        container.innerHTML = `
            <div class="empty-state">
                Rekomendasi belum dapat dimuat.
                ${escapeHTML(error.message)}
            </div>
        `;

        document.getElementById("totalRecommendations").textContent = "0";
    }
}

// ========================================
// 6. SESI BELAJAR AKTIF
// ========================================

async function loadActiveSession() {
    const container = document.getElementById("sessionCard");

    try {
        const response = await apiRequest("/checkin/active", {
            method: "GET"
        });
        const session = response?.data ?? null;

        const active = session &&
            session.status === "active";

        if (!active) {
            container.innerHTML = `
                <h3>Belum Ada Sesi Belajar</h3>
                <p>
                    Kamu belum memiliki sesi belajar aktif.
                    Pilih tempat belajar dan lakukan check-in melalui QR Code
                    untuk memulai sesi.
                </p>
            `;

            document.getElementById("activeSession").textContent = "0";
            return;
        }

        document.getElementById("activeSession").textContent = "1";

        const placeName =
            session.place_name ||
            session.study_place_name ||
            "Tempat belajar";

        const seatNumber =
            session.seat_number ||
            session.seat?.seat_number ||
            "-";

        const expiry =
            session.expires_at
                ? new Date(session.expires_at).toLocaleString("id-ID")
                : "Tidak tersedia";

        container.innerHTML = `
            <span class="session-status">SESI AKTIF</span>

            <h3>${escapeHTML(placeName)}</h3>

            <p>
                Nomor kursi: ${escapeHTML(seatNumber)}
            </p>

            <p>
                Batas waktu sesi: ${escapeHTML(expiry)}
            </p>
        `;

    } catch (error) {
        document.getElementById("activeSession").textContent = "-";

        container.innerHTML = `
            <p>
                Informasi sesi aktif belum dapat dimuat.
            </p>
        `;
    }
}

// ========================================
// 7. PENCARIAN DAN FILTER
// ========================================

document.getElementById("searchPlace").addEventListener(
    "input",
    filterPlaces
);

document.getElementById("categoryFilter").addEventListener(
    "change",
    filterPlaces
);

function filterPlaces() {
    const keyword = document
        .getElementById("searchPlace")
        .value.toLowerCase();

    const category = document
        .getElementById("categoryFilter")
        .value.toLowerCase();

    const filtered = allPlaces.filter(place => {
        const name = String(place.name || "").toLowerCase();
        const address = String(place.address || "").toLowerCase();
        const type = String(place.category || "").toLowerCase();

        const matchesKeyword =
            name.includes(keyword) ||
            address.includes(keyword);

        const matchesCategory =
            !category ||
            type.includes(category) ||
            (category === "cafe" && type.includes("kafe"));

        return matchesKeyword && matchesCategory;
    });

    renderPlaces(filtered);
}

// ========================================
// 8. LOGOUT
// ========================================

document.getElementById("logoutButton").addEventListener(
    "click",
    () => {
        localStorage.removeItem("access_token");
        localStorage.removeItem("studyspot_user");

        window.location.href = "login.html";
    }
);

// ========================================
// 9. INISIALISASI DASHBOARD
// ========================================

async function initializeDashboard() {
    const token = localStorage.getItem("access_token");

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    try {
        hideDashboardError();

        const user = await loadProfile();

        if (!user) return;

        await Promise.allSettled([
            loadPlaces(),
            loadRecommendations(),
            loadActiveSession()
        ]);

    } catch (error) {
        if (
            error.message.toLowerCase().includes("token") ||
            error.message.toLowerCase().includes("unauthorized")
        ) {
            localStorage.removeItem("access_token");
            localStorage.removeItem("studyspot_user");

            window.location.href = "login.html";
            return;
        }

        showDashboardError(
            "Dashboard gagal memuat profil: " + error.message
        );
    }
}

initializeDashboard();

// ========================================
// NAVIGASI DASHBOARD MAHASISWA
// Pola sama seperti dashboard administrator.
// ========================================
const studentSections = [...document.querySelectorAll(".student-section")];
const studentNavigation = [...document.querySelectorAll(".student-nav")];

function showStudentSection(sectionId) {
    for (const section of studentSections) {
        section.hidden = section.id !== sectionId;
    }
    for (const button of studentNavigation) {
        const selected = button.dataset.section === sectionId;
        button.classList.toggle("active", selected);
        button.setAttribute("aria-current", selected ? "page" : "false");
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
}

for (const button of studentNavigation) {
    button.addEventListener("click", () => showStudentSection(button.dataset.section));
}

showStudentSection("dashboardSection");

function activateStudentSectionFromHash() {
    const requested = window.location.hash.slice(1);
    if (studentSections.some(section => section.id === requested)) {
        showStudentSection(requested);
    }
}
window.addEventListener("hashchange", activateStudentSectionFromHash);
activateStudentSectionFromHash();
