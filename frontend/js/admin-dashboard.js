const adminMessage = document.getElementById("adminMessage");
const sections = [...document.querySelectorAll(".admin-section")];
const navigationButtons = [...document.querySelectorAll(".admin-nav")];

let places = [];
let criteria = [];
let editingPlaceId = null;
let editingSeatId = null;
let editingCriteriaId = null;

function escapeAdmin(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function showAdminMessage(message, type = "error") {
    adminMessage.textContent = message;
    adminMessage.className = `page-message ${type}`;
}

function clearAdminMessage() {
    adminMessage.textContent = "";
    adminMessage.className = "page-message";
}

function renderTable(headers, rows) {
    const emptyRow = `<tr><td colspan="${headers.length}">Belum ada data.</td></tr>`;
    return `
        <table>
            <thead><tr>${headers.map(header => `<th>${escapeAdmin(header)}</th>`).join("")}</tr></thead>
            <tbody>${rows.length ? rows.join("") : emptyRow}</tbody>
        </table>
    `;
}

function requireArray(value, resource) {
    if (!Array.isArray(value)) {
        throw new Error(`Format respons ${resource} dari server tidak valid.`);
    }
    return value;
}

async function performAdminAction(action) {
    clearAdminMessage();
    try {
        await action();
    } catch (error) {
        if (error.status === 401) {
            localStorage.removeItem("access_token");
            localStorage.removeItem("studyspot_user");
            window.location.href = "login.html";
            return;
        }
        showAdminMessage(error.message || "Terjadi kesalahan saat menghubungi server.");
    }
}

async function loadProfile() {
    const user = await apiRequest("/me");
    if (user.role !== "admin") {
        window.location.href = "dashboard.html";
        return false;
    }

    document.getElementById("adminName").textContent = user.name || "Administrator";
    document.getElementById("adminAvatar").textContent =
        (user.name || "A").trim().charAt(0).toUpperCase();
    return true;
}

function renderPlaceOptions() {
    const activePlaces = places.filter(place => place.is_active);
    const seatOptions = activePlaces.map(place =>
        `<option value="${place.id}">${escapeAdmin(place.name)}</option>`
    ).join("");
    const scoreOptions = places.map(place =>
        `<option value="${place.id}">${escapeAdmin(place.name)}${place.is_active ? "" : " (nonaktif)"}</option>`
    ).join("");

    const seatSelect = document.getElementById("seatPlace");
    const selectedSeatPlace = seatSelect.value;
    seatSelect.innerHTML = `<option value="">Pilih tempat</option>${seatOptions}`;
    if (activePlaces.some(place => String(place.id) === selectedSeatPlace)) {
        seatSelect.value = selectedSeatPlace;
    } else {
        // Jangan memilih tempat otomatis. QR hanya ditampilkan setelah admin memilih.
        seatSelect.value = "";
    }

    const scoreSelect = document.getElementById("scorePlace");
    const selectedScorePlace = scoreSelect.value;
    scoreSelect.innerHTML = `<option value="">Pilih tempat</option>${scoreOptions}`;
    if (places.some(place => String(place.id) === selectedScorePlace)) {
        scoreSelect.value = selectedScorePlace;
    }
}

function renderCriteriaOptions() {
    const select = document.getElementById("scoreCriteria");
    const previousValue = select.value;
    select.innerHTML = `<option value="">Pilih kriteria</option>${criteria.map(item =>
        `<option value="${item.id}">${escapeAdmin(item.name)}</option>`
    ).join("")}`;
    if (criteria.some(item => String(item.id) === previousValue)) {
        select.value = previousValue;
    }
}

async function loadPlaces() {
    places = requireArray(await apiRequest("/admin/places"), "tempat belajar");
    const rows = places.map(place => `
        <tr>
            <td>${escapeAdmin(place.name)}</td>
            <td>${escapeAdmin(place.category)}</td>
            <td>${escapeAdmin(place.verification_status)}</td>
            <td>${place.is_active ? "Aktif" : "Nonaktif"}</td>
            <td>${Number(place.total_seats) || 0}</td>
            <td class="admin-row-actions">
                <button class="admin-edit" aria-label="Edit ${escapeAdmin(place.name)}" data-edit-place="${place.id}">Edit</button>
                ${place.is_active
                    ? `<button class="admin-delete" data-toggle-place="${place.id}" data-next-active="false">Nonaktifkan</button>`
                    : `<button class="admin-activate" data-toggle-place="${place.id}" data-next-active="true">Aktifkan</button>`}
            </td>
        </tr>
    `);
    document.getElementById("placeTable").innerHTML = renderTable(
        ["Nama", "Kategori", "Verifikasi", "Status", "Kursi", "Aksi"],
        rows
    );
    renderPlaceOptions();
}

const seatQrObjectUrls = new Map();

async function loadSeatQrPreviews(seats) {
    const token = localStorage.getItem("access_token");

    await Promise.all(seats.map(async seat => {
        const image = document.querySelector(
            `[data-seat-qr-image="${seat.id}"]`
        );
        if (!image) return;

        try {
            const response = await fetch(
                `${API_BASE_URL}/seats/${encodeURIComponent(seat.id)}/qr`,
                { headers: token ? { Authorization: `Bearer ${token}` } : {} }
            );

            if (!response.ok) {
                const result = await response.json().catch(() => ({}));
                const error = new Error(result.detail || "QR tidak dapat dimuat.");
                error.status = response.status;
                throw error;
            }

            const imageUrl = URL.createObjectURL(await response.blob());

            // Jangan mencabut URL QR lama di awal pemuatan.
            // Permintaan loadSeats dapat berjalan berdekatan saat dropdown berubah.
            const previousUrl = seatQrObjectUrls.get(String(seat.id));
            image.src = imageUrl;
            image.hidden = false;
            image.alt = `QR Code kursi ${seat.seat_number}`;
            seatQrObjectUrls.set(String(seat.id), imageUrl);

            if (previousUrl) URL.revokeObjectURL(previousUrl);
        } catch (error) {
            if (error.status === 401) throw error;
            image.hidden = true;
            const cell = image.closest("td");
            if (cell) {
                const message = document.createElement("span");
                message.className = "qr-load-error";
                message.textContent = error.message || "QR belum tersedia";
                cell.querySelector(".qr-load-error")?.remove();
                cell.append(message);
            }
        }
    }));
}

async function loadSeats() {
    const placeId = document.getElementById("seatPlace").value;
    const container = document.getElementById("seatTable");
    if (!placeId) {
        container.innerHTML = renderTable(
            ["Kursi", "Status", "QR Code", "Aksi"],
            ['<tr><td colspan="4" class="empty-state">Pilih tempat belajar untuk menampilkan daftar kursi dan QR Code.</td></tr>']
        );
        return;
    }

    const seats = requireArray(await apiRequest(`/places/${encodeURIComponent(placeId)}/seats`), "kursi");
    const rows = seats.map(seat => `
        <tr>
            <td>${escapeAdmin(seat.seat_number)}</td>
            <td>${escapeAdmin(seat.status)}</td>
            <td class="seat-qr-cell">
                <img class="seat-qr-preview" data-seat-qr-image="${seat.id}" alt="Memuat QR kursi ${escapeAdmin(seat.seat_number)}" hidden>
                <button class="admin-edit" aria-label="Unduh QR kursi ${escapeAdmin(seat.seat_number)}" data-download-qr="${seat.id}">Unduh QR</button>
            </td>
            <td class="admin-row-actions">
                ${seat.status === "available"
                    ? `<button class="admin-edit" aria-label="Edit kursi ${escapeAdmin(seat.seat_number)}" data-edit-seat="${seat.id}" data-seat-number="${escapeAdmin(seat.seat_number)}">Edit</button>
                       <button class="admin-delete" aria-label="Hapus kursi ${escapeAdmin(seat.seat_number)}" data-delete-seat="${seat.id}">Hapus</button>`
                    : "Sedang digunakan"}
            </td>
        </tr>
    `);
    container.innerHTML = renderTable(["Kursi", "Status", "QR Code", "Aksi"], rows);
    await loadSeatQrPreviews(seats);
}

async function loadCriteria() {
    criteria = requireArray(await apiRequest("/criteria"), "kriteria");
    const rows = criteria.map(item => `
        <tr>
            <td>${escapeAdmin(item.name)}</td>
            <td>${Number(item.weight).toFixed(2)}</td>
            <td>${escapeAdmin(item.type)}</td>
            <td class="admin-row-actions">
                <button class="admin-edit" aria-label="Edit kriteria ${escapeAdmin(item.name)}" data-edit-criteria="${item.id}">Edit</button>
                <button class="admin-delete" aria-label="Hapus kriteria ${escapeAdmin(item.name)}" data-delete-criteria="${item.id}">Hapus</button>
            </td>
        </tr>
    `);
    document.getElementById("criteriaTable").innerHTML = renderTable(
        ["Kriteria", "Bobot", "Jenis", "Aksi"],
        rows
    );
    renderCriteriaOptions();
    updateCriteriaTotal();
}

function updateCriteriaTotal() {
    const total = criteria.reduce((sum, item) => sum + Number(item.weight), 0);
    const element = document.getElementById("criteriaWeightTotal");
    element.textContent = `Total bobot saat ini: ${total.toFixed(2)} (SAW memerlukan total 1.00).`;
    element.classList.toggle("criteria-total-invalid", Math.abs(total - 1) > 0.000001);
}

async function loadScores() {
    const placeId = document.getElementById("scorePlace").value;
    const container = document.getElementById("scoreTable");
    if (!placeId) {
        document.getElementById("scoreCoverage").textContent = "";
        container.innerHTML = renderTable(["Kriteria", "Nilai", "Aksi"], []);
        return;
    }

    const scores = requireArray(
        await apiRequest(`/places/${encodeURIComponent(placeId)}/scores`),
        "nilai tempat"
    );
    const scoresByCriteria = new Map(scores.map(item => [Number(item.criteria_id), item]));
    const rows = criteria.map(item => {
        const score = scoresByCriteria.get(Number(item.id));
        return `
            <tr>
                <td>${escapeAdmin(item.name)}</td>
                <td>${score ? Number(score.score).toFixed(2) : "Belum dinilai"}</td>
                <td>${score
                    ? `<button class="admin-delete" aria-label="Hapus nilai untuk ${escapeAdmin(item.name)}" data-delete-score="${score.id}">Hapus</button>`
                    : "Tambahkan nilai melalui formulir di atas"}</td>
            </tr>
        `;
    });
    container.innerHTML = renderTable(["Kriteria", "Nilai", "Aksi"], rows);
    const place = places.find(item => Number(item.id) === Number(placeId));
    const verifiedAndActive = place?.is_active && place.verification_status === "verified";
    document.getElementById("scoreCoverage").textContent = verifiedAndActive
        ? `Kelengkapan nilai SAW: ${scoresByCriteria.size} dari ${criteria.length} kriteria${scoresByCriteria.size === criteria.length ? " (lengkap)." : " (belum lengkap; rekomendasi SAW belum dapat dihitung)."}`
        : "Tempat ini belum aktif dan terverifikasi; nilainya tidak digunakan dalam rekomendasi SAW.";
}

async function loadAudit() {
    const [logsResponse, requestSummary] = await Promise.all([
        apiRequest("/audit-logs"),
        apiRequest("/audit-logs/request-summary")
    ]);
    const logs = requireArray(logsResponse, "audit log");
    const statuses = Object.entries(requestSummary.frequency_by_status || {});
    const endpointsByStatus = requestSummary.endpoints_by_status || {};
    const uniqueIps = Array.isArray(requestSummary.unique_ips)
        ? requestSummary.unique_ips
        : [];
    const requestHistory = Array.isArray(requestSummary.activity_history)
        ? requestSummary.activity_history
        : [];

    document.getElementById("requestLogSummary").innerHTML = `
        <div class="request-log-cards">
            <p>Total request <strong>${Number(requestSummary.total_requests) || 0}</strong></p>
            <p>IP unik <strong>${uniqueIps.length}</strong></p>
        </div>
        <h4>Frekuensi Status HTTP</h4>
        ${renderTable(
            ["Status HTTP", "Frekuensi"],
            statuses.map(([status, count]) => `
                <tr><td>${escapeAdmin(status)}</td><td>${Number(count) || 0}</td></tr>
            `)
        )}
        <h4>Endpoint per Status</h4>
        ${renderTable(
            ["Status HTTP", "Endpoint"],
            Object.entries(endpointsByStatus).map(([status, endpoints]) => `
                <tr>
                    <td>${escapeAdmin(status)}</td>
                    <td>${(Array.isArray(endpoints) ? endpoints : [])
                        .map(endpoint => escapeAdmin(endpoint)).join("<br>") || "-"}
                    </td>
                </tr>
            `)
        )}
        <h4>Alamat IP Unik</h4>
        <p class="request-log-ips">${uniqueIps.map(ip => escapeAdmin(ip)).join(", ") || "Belum ada request."}</p>
    `;

    const requestRows = requestHistory.map(log => `
        <tr>
            <td>${escapeAdmin(log.ip_address)}</td>
            <td>${escapeAdmin(log.endpoint)}</td>
            <td>${escapeAdmin(log.status_code)}</td>
            <td>${log.created_at ? escapeAdmin(new Date(log.created_at).toLocaleString("id-ID")) : "-"}</td>
        </tr>
    `);
    document.getElementById("requestLogHistory").innerHTML = renderTable(
        ["IP Address", "Endpoint", "Status HTTP", "Waktu"],
        requestRows
    );

    const rows = logs.filter(log => log.activity !== "HTTP_REQUEST").map(log => `
        <tr>
            <td>${escapeAdmin(log.activity)}</td>
            <td>${escapeAdmin(log.description || "-")}</td>
            <td>${log.created_at ? escapeAdmin(new Date(log.created_at).toLocaleString("id-ID")) : "-"}</td>
        </tr>
    `);
    document.getElementById("auditTable").innerHTML =
        renderTable(["Aktivitas", "Deskripsi", "Waktu"], rows);
}

function showSection(sectionId) {
    for (const section of sections) {
        section.hidden = section.id !== sectionId;
    }
    for (const button of navigationButtons) {
        const selected = button.dataset.section === sectionId;
        button.classList.toggle("active", selected);
        button.setAttribute("aria-current", selected ? "page" : "false");
    }
}

function resetPlaceForm() {
    editingPlaceId = null;
    document.getElementById("placeForm").reset();
    document.getElementById("placeSubmit").textContent = "Tambah Tempat";
    document.getElementById("placeVerification").disabled = true;
    document.getElementById("placeActive").disabled = true;
    document.getElementById("placeCancelEdit").hidden = true;
}

function resetSeatForm() {
    editingSeatId = null;
    document.getElementById("seatNumber").value = "";
    document.getElementById("seatPlace").disabled = false;
    document.getElementById("seatSubmit").textContent = "Tambah Kursi";
    document.getElementById("seatCancelEdit").hidden = true;
}

function resetCriteriaForm() {
    editingCriteriaId = null;
    document.getElementById("criteriaForm").reset();
    document.getElementById("criteriaSubmit").textContent = "Tambah Kriteria";
    document.getElementById("criteriaCancelEdit").hidden = true;
    updateCriteriaTotal();
}

function beginPlaceEdit(place) {
    editingPlaceId = place.id;
    document.getElementById("placeName").value = place.name || "";
    document.getElementById("placeAddress").value = place.address || "";
    document.getElementById("placeDistrict").value = place.district || "";
    document.getElementById("placeCategory").value = place.category || "";
    document.getElementById("placePhone").value = place.phone || "";
    document.getElementById("placeWebsite").value = place.website || "";
    document.getElementById("placeFacilities").value = Array.isArray(place.facilities)
        ? place.facilities.join(", ")
        : (place.facilities || "");
    document.getElementById("placeVerification").value = place.verification_status;
    document.getElementById("placeActive").value = String(place.is_active);
    document.getElementById("placeVerification").disabled = false;
    document.getElementById("placeActive").disabled = false;
    document.getElementById("placeSubmit").textContent = "Simpan Perubahan";
    document.getElementById("placeCancelEdit").hidden = false;
    document.getElementById("placeName").focus();
}

function beginCriteriaEdit(item) {
    editingCriteriaId = item.id;
    document.getElementById("criteriaName").value = item.name;
    document.getElementById("criteriaWeight").value = item.weight;
    document.getElementById("criteriaType").value = item.type;
    document.getElementById("criteriaSubmit").textContent = "Simpan Perubahan";
    document.getElementById("criteriaCancelEdit").hidden = false;
    document.getElementById("criteriaName").focus();
}

function beginSeatEdit(seatId, seatNumber) {
    editingSeatId = Number(seatId);
    document.getElementById("seatPlace").disabled = true;
    document.getElementById("seatNumber").value = seatNumber;
    document.getElementById("seatSubmit").textContent = "Simpan Perubahan";
    document.getElementById("seatCancelEdit").hidden = false;
    document.getElementById("seatNumber").focus();
}

async function submitPlaceForm(event) {
    event.preventDefault();
    const place = {
        name: document.getElementById("placeName").value.trim(),
        address: document.getElementById("placeAddress").value.trim(),
        district: document.getElementById("placeDistrict").value.trim() || null,
        category: document.getElementById("placeCategory").value.trim(),
        phone: document.getElementById("placePhone").value.trim() || null,
        website: document.getElementById("placeWebsite").value.trim() || null,
        facilities: document.getElementById("placeFacilities").value.trim() || null
    };

    if (editingPlaceId !== null) {
        place.verification_status = document.getElementById("placeVerification").value;
        place.is_active = document.getElementById("placeActive").value === "true";
    } else {
        place.access_type = "public";
    }

    await performAdminAction(async () => {
        await apiRequest(
            editingPlaceId === null ? "/places" : `/places/${editingPlaceId}`,
            {
                method: editingPlaceId === null ? "POST" : "PUT",
                body: JSON.stringify(place)
            }
        );
        resetPlaceForm();
        await loadPlaces();
        showAdminMessage("Data tempat berhasil disimpan.", "success");
    });
}

async function submitSeatForm(event) {
    event.preventDefault();
    const placeId = document.getElementById("seatPlace").value;
    if (!placeId) {
        showAdminMessage("Pilih tempat belajar terlebih dahulu.");
        return;
    }
    const seatNumber = document.getElementById("seatNumber").value.trim();

    await performAdminAction(async () => {
        await apiRequest(
            editingSeatId === null ? "/seats" : `/seats/${editingSeatId}`,
            {
                method: editingSeatId === null ? "POST" : "PUT",
                body: JSON.stringify(editingSeatId === null
                    ? { place_id: Number(placeId), seat_number: seatNumber }
                    : { seat_number: seatNumber })
            }
        );
        resetSeatForm();
        await loadPlaces();
        await loadSeats();
        showAdminMessage("Data kursi berhasil disimpan.", "success");
    });
}

async function submitCriteriaForm(event) {
    event.preventDefault();
    const data = {
        name: document.getElementById("criteriaName").value.trim(),
        weight: Number(document.getElementById("criteriaWeight").value),
        type: document.getElementById("criteriaType").value
    };

    await performAdminAction(async () => {
        await apiRequest(
            editingCriteriaId === null ? "/criteria" : `/criteria/${editingCriteriaId}`,
            {
                method: editingCriteriaId === null ? "POST" : "PUT",
                body: JSON.stringify(data)
            }
        );
        resetCriteriaForm();
        await loadCriteria();
        await loadScores();
        showAdminMessage("Kriteria berhasil disimpan.", "success");
    });
}

async function submitScoreForm(event) {
    event.preventDefault();
    const placeId = Number(document.getElementById("scorePlace").value);
    const criteriaId = Number(document.getElementById("scoreCriteria").value);
    if (!placeId || !criteriaId) {
        showAdminMessage("Pilih tempat dan kriteria sebelum menyimpan nilai.");
        return;
    }

    await performAdminAction(async () => {
        await apiRequest("/places/scores", {
            method: "POST",
            body: JSON.stringify({
                place_id: placeId,
                criteria_id: criteriaId,
                score: Number(document.getElementById("scoreValue").value)
            })
        });
        document.getElementById("scoreValue").value = "";
        await loadScores();
        showAdminMessage("Nilai berhasil disimpan atau diperbarui.", "success");
    });
}

async function downloadSeatQr(seatId) {
    const token = localStorage.getItem("access_token");
    const response = await fetch(`${API_BASE_URL}/seats/${encodeURIComponent(seatId)}/qr`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {}
    });
    if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        const error = new Error(result.detail || "QR kursi tidak dapat diunduh.");
        error.status = response.status;
        throw error;
    }

    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = `seat_${seatId}.png`;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function handleTableAction(event) {
    const button = event.target.closest("button");
    if (!button) return;

    if (button.dataset.editPlace) {
        const place = places.find(item => Number(item.id) === Number(button.dataset.editPlace));
        if (place) beginPlaceEdit(place);
        return;
    }
    if (button.dataset.editSeat) {
        beginSeatEdit(button.dataset.editSeat, button.dataset.seatNumber);
        return;
    }
    if (button.dataset.editCriteria) {
        const item = criteria.find(value => Number(value.id) === Number(button.dataset.editCriteria));
        if (item) beginCriteriaEdit(item);
        return;
    }

    await performAdminAction(async () => {
        if (button.dataset.togglePlace) {
            const active = button.dataset.nextActive === "true";
            await apiRequest(`/places/${button.dataset.togglePlace}`, {
                method: "PUT",
                body: JSON.stringify({ is_active: active })
            });
            await loadPlaces();
            showAdminMessage(`Tempat berhasil ${active ? "diaktifkan" : "dinonaktifkan"}.`, "success");
        } else if (button.dataset.deleteSeat) {
            if (!window.confirm("Hapus kursi ini? QR code kursi juga akan dihapus.")) return;
            await apiRequest(`/seats/${button.dataset.deleteSeat}`, { method: "DELETE" });
            await loadPlaces();
            await loadSeats();
            showAdminMessage("Kursi berhasil dihapus.", "success");
        } else if (button.dataset.deleteCriteria) {
            if (!window.confirm("Hapus kriteria ini? Kriteria yang memiliki nilai tidak bisa dihapus.")) return;
            await apiRequest(`/criteria/${button.dataset.deleteCriteria}`, { method: "DELETE" });
            await loadCriteria();
            await loadScores();
            showAdminMessage("Kriteria berhasil dihapus.", "success");
        } else if (button.dataset.deleteScore) {
            if (!window.confirm("Hapus nilai alternatif ini?")) return;
            await apiRequest(`/places/scores/${button.dataset.deleteScore}`, { method: "DELETE" });
            await loadScores();
            showAdminMessage("Nilai berhasil dihapus.", "success");
        } else if (button.dataset.downloadQr) {
            await downloadSeatQr(button.dataset.downloadQr);
            showAdminMessage("QR kursi berhasil diunduh.", "success");
        }
    });
}

for (const button of navigationButtons) {
    button.addEventListener("click", () => {
        const sectionId = button.dataset.section;
        showSection(sectionId);
        const loaders = {
            seatsSection: loadSeats,
            scoresSection: loadScores,
            auditSection: loadAudit
        };
        if (loaders[sectionId]) {
            void performAdminAction(loaders[sectionId]);
        }
    });
}

document.getElementById("placeForm").addEventListener("submit", submitPlaceForm);
document.getElementById("seatForm").addEventListener("submit", submitSeatForm);
document.getElementById("seatSubmit").addEventListener("click", event => {
    event.preventDefault();
    void submitSeatForm(event);
});
document.getElementById("criteriaForm").addEventListener("submit", submitCriteriaForm);
document.getElementById("scoreForm").addEventListener("submit", submitScoreForm);
document.getElementById("placeCancelEdit").addEventListener("click", resetPlaceForm);
document.getElementById("seatCancelEdit").addEventListener("click", resetSeatForm);
document.getElementById("criteriaCancelEdit").addEventListener("click", resetCriteriaForm);
const seatPlaceSelect = document.getElementById("seatPlace");

// Muat daftar kursi dan QR setiap kali admin mengganti tempat.
seatPlaceSelect.addEventListener("change", () => {
    showSection("seatsSection");
    void performAdminAction(async () => {
        await loadSeats();
    });
});

document.getElementById("scorePlace").addEventListener("change", () => {
    void performAdminAction(loadScores);
});
document.getElementById("criteriaWeight").addEventListener("input", () => {
    const proposedWeight = Number(document.getElementById("criteriaWeight").value) || 0;
    const original = criteria.find(item => Number(item.id) === Number(editingCriteriaId));
    const total = criteria.reduce((sum, item) => sum + Number(item.weight), 0)
        - (original ? Number(original.weight) : 0)
        + proposedWeight;
    document.getElementById("criteriaWeightTotal").textContent =
        `Total bobot setelah disimpan: ${total.toFixed(2)} (SAW memerlukan total 1.00).`;
    document.getElementById("criteriaWeightTotal").classList.toggle(
        "criteria-total-invalid",
        Math.abs(total - 1) > 0.000001
    );
});
document.getElementById("refreshPlaces").addEventListener("click", () => {
    void performAdminAction(loadPlaces);
});
document.getElementById("placeTable").addEventListener("click", handleTableAction);
document.getElementById("seatTable").addEventListener("click", handleTableAction);
document.getElementById("criteriaTable").addEventListener("click", handleTableAction);
document.getElementById("scoreTable").addEventListener("click", handleTableAction);

document.getElementById("adminLogout").addEventListener("click", () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("studyspot_user");
    window.location.href = "login.html";
});

async function initializeAdmin() {
    if (!localStorage.getItem("access_token")) {
        window.location.href = "login.html";
        return;
    }
    try {
        const authorized = await loadProfile();
        if (!authorized) return;
        await Promise.all([loadPlaces(), loadCriteria()]);
        // Awal halaman: belum ada tempat dipilih, jadi QR belum ditampilkan.
        await loadSeats();
    } catch (error) {
        if (error.status === 401) {
            localStorage.removeItem("access_token");
            localStorage.removeItem("studyspot_user");
            window.location.href = "login.html";
            return;
        }
        showAdminMessage(error.message || "Dashboard admin tidak dapat dimuat.");
    }
}

void initializeAdmin();
