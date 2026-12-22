const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

const layout = (title, body) => `<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title>
<style>body{font-family:sans-serif;max-width:40rem;margin:auto;padding:1rem}</style></head>
<body><h1>${title}</h1>${body}</body></html>`;

const row = (p) => `<li><b>${esc(p.name)}</b> ${esc(p.address)}</li>`;

const csr = `<p id="state">Memuat data...</p><ul id="list"></ul><script>
const esc = ${esc.toString()};
const row = ${row.toString()};
fetch("/api/places").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then((d) => { list.innerHTML = d.map(row).join(""); state.textContent = d.length ? "" : "Belum ada data"; })
  .catch(() => { state.textContent = "Gagal memuat data. Coba lagi nanti."; });
</script>`;

const monitoring = `<p>Status: <b id="status">menghubungkan</b> | Online: <b id="online">0</b></p>
<ul id="log"></ul><script src="/socket.io/socket.io.js"></script><script>
const socket = io();
const add = (time, text) => {
  const li = document.createElement("li");
  li.textContent = "[" + new Date(time).toLocaleTimeString("id-ID") + "] " + text;
  log.prepend(li);
  if (log.children.length > 50) log.lastChild.remove();
};
socket.on("connect", () => { document.getElementById("status").textContent = "terhubung"; });
socket.on("disconnect", () => { document.getElementById("status").textContent = "terputus"; });
socket.on("online_users", (d) => { online.textContent = d.count; add(d.timestamp, "Pengguna online: " + d.count); });
socket.on("server_push", (d) => add(d.timestamp, d.message));
</script>`;

function createPageHandler(getJson) {
  return async (req, res) => {
    const path = req.url.split("?")[0];
    const send = (code, body, type = "text/html") => {
      res.writeHead(code, { "Content-Type": `${type}; charset=utf-8` });
      res.end(body);
    };
    if (path === "/csr") return send(200, layout("Tempat Belajar (CSR)", csr));
    if (path === "/monitoring") return send(200, layout("Monitoring Real-Time", monitoring));
    if (path !== "/ssr" && path !== "/api/places") return send(404, "Tidak ditemukan", "text/plain");
    try {
      const places = await getJson("/places");
      if (path === "/api/places") return send(200, JSON.stringify(places), "application/json");
      return send(200, layout("Tempat Belajar (SSR)", `<ul>${places.map(row).join("")}</ul>`));
    } catch {
      return send(502, layout("Gagal memuat", "<p>API tidak dapat dihubungi.</p>"));
    }
  };
}

module.exports = { createPageHandler };
