
const historyList = document.getElementById("historyList");
const historyMessage = document.getElementById("historyMessage");

const totalSessions = document.getElementById("totalSessions");
const completedSessions = document.getElementById("completedSessions");
const totalDuration = document.getElementById("totalDuration");

const refreshHistory = document.getElementById("refreshHistory");

function formatHistoryDate(value) {
    if (!value) return "-";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return "-";

    return date.toLocaleString("id-ID", {
        dateStyle: "medium",
        timeStyle: "short"
    });
}

function escapeHistoryHTML(value) {
    return String(value ?? "-").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function getSessionDuration(session) {
    const start = new Date(session.checkin_time);

    let end;

    if (session.checkout_time) {
        end = new Date(session.checkout_time);
    } else if (session.status === "expired") {
        end = new Date(session.expires_at);
    } else {
        end = new Date();
    }

    if (
        Number.isNaN(start.getTime()) ||
        Number.isNaN(end.getTime())
    ) {
        return 0;
    }

    return Math.max(0, end - start);
}

function formatDuration(milliseconds) {
    const totalMinutes = Math.floor(milliseconds / 60000);
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;

    if (hours === 0) return `${minutes} menit`;

    return `${hours} jam ${minutes} menit`;
}

function getStatusLabel(status) {
    const labels = {
        active: "Aktif",
        completed: "Selesai",
        expired: "Kedaluwarsa"
    };

    return labels[status] || status || "Tidak diketahui";
}

function renderHistory(history) {
    totalSessions.textContent = history.length;

    const completed = history.filter(
        item => item.status === "completed"
    ).length;

    completedSessions.textContent = completed;

    const duration = history.reduce(
        (total, item) => total + getSessionDuration(item),
        0
    );

    totalDuration.textContent = formatDuration(duration);

    if (history.length === 0) {
        historyList.innerHTML = `
            <div class="history-empty">
                <h3>Belum Ada Riwayat Belajar</h3>
                <p>Mulai sesi belajar dengan scan atau upload QR Code kursi.</p>
            </div>
        `;
        return;
    }

    historyList.innerHTML = history.map(session => {
        const status = session.status || "unknown";

        const placeName = escapeHistoryHTML(
            session.place_name || "Tempat Belajar"
        );

        const seatNumber = escapeHistoryHTML(
            session.seat_number || "-"
        );

        const durationText = formatDuration(
            getSessionDuration(session)
        );

        return `
            <article class="history-item">

                <div class="history-item-top">
                    <div>
                        <h3>${placeName}</h3>
                        <span class="history-seat">
                            Kursi ${seatNumber}
                        </span>
                    </div>

                    <span class="history-status status-${escapeHistoryHTML(status)}">
                        ${escapeHistoryHTML(getStatusLabel(status))}
                    </span>
                </div>

                <div class="history-details">

                    <div class="history-detail">
                        <span>Waktu Check-in</span>
                        <strong>
                            ${escapeHistoryHTML(
                                formatHistoryDate(session.checkin_time)
                            )}
                        </strong>
                    </div>

                    <div class="history-detail">
                        <span>Waktu Check-out</span>
                        <strong>
                            ${escapeHistoryHTML(
                                formatHistoryDate(session.checkout_time)
                            )}
                        </strong>
                    </div>

                    <div class="history-detail">
                        <span>Durasi Belajar</span>
                        <strong>${escapeHistoryHTML(durationText)}</strong>
                    </div>

                </div>

            </article>
        `;
    }).join("");
}

async function loadHistory() {
    historyList.innerHTML = `
        <div class="history-loading">
            Memuat riwayat belajar...
        </div>
    `;

    historyMessage.hidden = true;

    try {
        const result = await apiRequest("/checkin/history", {
            method: "GET"
        });

        const history = Array.isArray(result)
            ? result
            : result.data || [];

        renderHistory(history);

    } catch (error) {
        historyList.innerHTML = `
            <div class="history-empty">
                Riwayat belajar tidak dapat dimuat.
            </div>
        `;

        historyMessage.textContent = error.message;
        historyMessage.hidden = false;
    }
}

refreshHistory.addEventListener("click", loadHistory);

if (!localStorage.getItem("access_token")) {
    window.location.href = "login.html";
} else {
    loadHistory();
}
