[Reading 75 lines from start (total: 75 lines, 0 remaining)]

(function () {
  const socketUrl = typeof SOCKET_URL !== "undefined" ? SOCKET_URL : "";
  const onlineCount = document.getElementById("onlineCount");
  const connectionStatus = document.getElementById("connectionStatus");
  const lastUpdate = document.getElementById("lastUpdate");
  const history = document.getElementById("monitorHistory");

  function addHistory(message, timestamp) {
    const item = document.createElement("li");
    const time = document.createElement("span");
    time.className = "monitor-time";
    time.textContent = new Date(timestamp || Date.now()).toLocaleString("id-ID");
    item.append(time, document.createTextNode(message));
    history.prepend(item);
    while (history.children.length > 30) history.lastElementChild.remove();
  }

  if (typeof io === "undefined" || !socketUrl) {
    connectionStatus.textContent = "Library Socket.IO tidak tersedia";
    return;
  }

  const socket = io(socketUrl, { transports: ["websocket", "polling"] });

  socket.on("connect", () => {
    connectionStatus.textContent = "Terhubung";
    addHistory("Klien monitoring terhubung ke server.", new Date().toISOString());
  });

  socket.on("disconnect", () => {
    connectionStatus.textContent = "Terputus";
    addHistory("Koneksi monitoring terputus.", new Date().toISOString());
  });

  socket.on("connect_error", (error) => {
    connectionStatus.textContent = "Gagal terhubung";
    addHistory("Kesalahan koneksi: " + error.message, new Date().toISOString());
  });

  socket.on("online_users", (payload) => {
    onlineCount.textContent = Number(payload.count) || 0;
    lastUpdate.textContent = new Date(payload.timestamp).toLocaleTimeString("id-ID");
    addHistory("Jumlah pengguna online: " + onlineCount.textContent, payload.timestamp);
  });

  socket.on("server_push", (payload) => {
    lastUpdate.textContent = new Date(payload.timestamp).toLocaleTimeString("id-ID");
    addHistory(payload.message + " Klien aktif: " + payload.connected_clients, payload.timestamp);
  });

  socket.on("activity_update", (payload) => {
    addHistory("Status kursi " + payload.seat_id + " berubah dari " +
      payload.previous_status + " menjadi " + payload.status, payload.timestamp);
  });

  window.addEventListener("beforeunload", () => socket.close());
})();

  // Isi identitas pengguna pada sidebar monitoring.
  try {
    const user = JSON.parse(localStorage.getItem("studyspot_user") || "{}");
    const name = user.name || "Mahasiswa";
    const initial = name.trim().charAt(0).toUpperCase() || "S";
    document.getElementById("monitorName").textContent = name;
    document.getElementById("monitorAvatar").textContent = initial;
    document.getElementById("monitorTopAvatar").textContent = initial;
  } catch (_) {
    // Tetap gunakan label default jika data profil lokal tidak tersedia.
  }

  document.getElementById("monitorLogout")?.addEventListener("click", () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("studyspot_user");
    window.location.href = "login.html";
  });

[executed on device: dini-maniss (82c7e5a4-f0ac-4369-8cbf-55f2e54431d6)]