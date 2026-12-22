const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

const layout = (title, body) => `<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title>
<style>
:root{--green:#2f7d5c;--green-dark:#15533e;--green-light:#edf7f1;--text:#19352a;--muted:#718278;--border:#dde8e1}
*{box-sizing:border-box}body{margin:0;font-family:Inter,"Segoe UI",sans-serif;color:var(--text);background:radial-gradient(circle at 85% 12%,rgba(179,218,196,.38),transparent 24rem),#f8fbf9}
.shell{max-width:1120px;margin:0 auto;padding:48px 24px 64px}.brand-row{display:flex;justify-content:space-between;align-items:flex-start;gap:20px;margin-bottom:28px}.brand{font-size:28px;font-weight:800;letter-spacing:-1.5px}.brand span{color:#78a58c}.eyebrow{display:block;margin-bottom:8px;color:var(--green);font-size:11px;font-weight:800;letter-spacing:1.8px}.hero-title{font-size:38px;line-height:1.12;margin:0 0 10px;letter-spacing:-1.5px}.subtitle{margin:0;color:var(--muted);font-size:14px}.render-badge{border:1px solid #cfe2d6;background:rgba(237,247,241,.92);color:var(--green);border-radius:999px;padding:8px 12px;font-size:11px;font-weight:800}.panel{border:1px solid rgba(221,232,225,.92);border-radius:22px;background:rgba(255,255,255,.94);box-shadow:0 18px 50px rgba(38,89,66,.08);padding:26px}.place-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;padding:0;list-style:none}.place-card{border:1px solid var(--border);border-radius:16px;padding:20px;background:white;transition:.18s ease}.place-card:hover{transform:translateY(-4px);box-shadow:0 16px 38px rgba(38,89,66,.11)}.category{display:inline-block;padding:6px 9px;border-radius:999px;background:var(--green-light);color:var(--green);font-size:10px;font-weight:800;text-transform:uppercase}.place-card h2{font-size:17px;margin:14px 0 8px}.place-address{color:var(--muted);font-size:12px;line-height:1.7}.state{min-height:52px;display:flex;align-items:center;color:var(--muted);font-size:13px}.state.loading::before{content:"";width:16px;height:16px;margin-right:9px;border:2px solid #d2e5d9;border-top-color:var(--green);border-radius:50%;animation:spin .8s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}.error-panel{border:1px solid #f2d2cf;background:#fff7f6;color:#a94b43;border-radius:16px;padding:18px}.empty-panel{text-align:center;padding:38px;color:var(--muted)}
@media(max-width:780px){.shell{padding:28px 16px}.brand-row{flex-direction:column}.hero-title{font-size:30px}.place-grid{grid-template-columns:1fr}.panel{padding:16px}}
</style></head><body><main class="shell"><div class="brand-row"><div><span class="eyebrow">STUDYSPOT STUDENT AREA</span><a class="brand" style="color:inherit;text-decoration:none" href="/">StudySpot<span>.</span></a></div><span class="render-badge">${esc(title.includes("CSR") ? "CLIENT-SIDE RENDERING" : title.includes("SSR") ? "SERVER-SIDE RENDERING" : "STUDYSPOT")}</span></div><h1 class="hero-title">${esc(title)}</h1><p class="subtitle">Temukan tempat belajar yang tersedia dari data StudySpot.</p><section class="panel">${body}</section></main></body></html>`;

const row = (p) => `<article class="place-card"><span class="category">${esc(p.category || "Tempat Belajar")}</span><h2>${esc(p.name)}</h2><p class="place-address">⌖ ${esc(p.address)}${p.district ? `<br>${esc(p.district)}` : ""}</p></article>`;

const csr = `<p id="state" class="state loading" role="status" aria-live="polite">Memuat daftar tempat belajar...</p>
<div id="place-list" class="place-grid"></div><script>
(async () => {
  const state = document.getElementById("state");
  const list = document.getElementById("place-list");
  try {
    const response = await fetch("/api/places");
    if (!response.ok) throw new Error("Permintaan daftar tempat gagal.");
    const places = await response.json();
    if (!Array.isArray(places)) throw new Error("Respons daftar tempat tidak valid.");
    state.classList.remove("loading");
    const rows = places.map((place) => {
      const item = document.createElement("article");
      item.className = "place-card";
      const category = document.createElement("span");
      category.className = "category";
      category.textContent = place.category || "Tempat Belajar";
      const name = document.createElement("h2");
      name.textContent = place.name || "";
      const address = document.createElement("p");
      address.className = "place-address";
      address.textContent = "⌖ " + (place.address || "");
      item.append(category, name, address);
      return item;
    });
    list.replaceChildren(...rows);
    state.textContent = places.length ? "" : "Belum ada tempat belajar.";
  } catch {
    state.classList.remove("loading");
    state.textContent = "Gagal memuat daftar tempat belajar. Coba lagi nanti.";
  }
})();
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
      if (!Array.isArray(places)) {
        throw new Error("StudySpot API response for /places must be an array");
      }
      if (path === "/api/places") {
        return send(200, JSON.stringify(places), "application/json");
      }
      const content = places.length
        ? `<div class="place-grid">${places.map(row).join("")}</div>`
        : '<div class="empty-panel">Belum ada tempat belajar.</div>';
      return send(200, layout("Tempat Belajar (SSR)", content));
    } catch {
      if (path === "/api/places") {
        return send(
          502,
          JSON.stringify({ detail: "Tempat belajar tidak dapat dimuat dari backend." }),
          "application/json",
        );
      }
      return send(502, layout("Gagal memuat tempat belajar", "<p>API StudySpot tidak dapat dihubungi.</p>"));
    }
  };
}

module.exports = { createPageHandler };
