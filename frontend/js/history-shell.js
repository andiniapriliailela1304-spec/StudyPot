document.addEventListener("DOMContentLoaded", () => {
    let user = {};
    try { user = JSON.parse(localStorage.getItem("studyspot_user") || "{}"); } catch (_) {}
    const name = user.name || user.full_name || "Mahasiswa";
    const initial = name.trim().charAt(0).toUpperCase() || "S";
    for (const id of ["historyUserName"]) {
        const el = document.getElementById(id);
        if (el) el.textContent = name;
    }
    for (const id of ["historyAvatar", "historyTopAvatar"]) {
        const el = document.getElementById(id);
        if (el) el.textContent = initial;
    }
    document.getElementById("historyLogout")?.addEventListener("click", () => {
        localStorage.removeItem("access_token");
        localStorage.removeItem("studyspot_user");
        window.location.href = "login.html";
    });
});
