const assert = require("node:assert/strict");
const http = require("node:http");
const test = require("node:test");

const { createRealtimeServer } = require("../server");

function listen(server) {
  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      server.removeListener("error", reject);
      resolve(server.address());
    });
  });
}

test("CSR and SSR pages use the same place API and report backend failures", async (t) => {
  const places = [
    { id: 1, name: "Ruang & Fokus", address: "Kampus <Utama>" },
  ];
  let apiUnavailable = false;
  const apiServer = http.createServer((request, response) => {
    if (apiUnavailable) {
      response.writeHead(503).end();
      return;
    }
    response.setHeader("content-type", "application/json");
    if (request.url === "/places") {
      response.end(JSON.stringify(places));
      return;
    }
    if (request.url === "/places/1/seats") {
      response.end("[]");
      return;
    }
    response.writeHead(404).end();
  });
  const apiAddress = await listen(apiServer);
  const realtime = createRealtimeServer({
    apiBaseUrl: `http://127.0.0.1:${apiAddress.port}`,
    pollIntervalMs: 60_000,
    corsOrigins: ["*"],
  });
  const address = await realtime.start(0, "127.0.0.1");
  const baseUrl = `http://127.0.0.1:${address.port}`;

  t.after(async () => {
    await realtime.stop();
    await new Promise((resolve) => apiServer.close(resolve));
  });

  const csrResponse = await fetch(`${baseUrl}/csr`);
  const csrHtml = await csrResponse.text();
  assert.equal(csrResponse.status, 200);
  assert.match(csrHtml, /Memuat daftar tempat belajar/);
  assert.match(csrHtml, /fetch\("\/api\/places"\)/);
  assert.doesNotMatch(csrHtml, /Ruang &amp; Fokus/);

  const apiResponse = await fetch(`${baseUrl}/api/places`);
  assert.equal(apiResponse.status, 200);
  assert.deepEqual(await apiResponse.json(), places);

  const ssrResponse = await fetch(`${baseUrl}/ssr`);
  const ssrHtml = await ssrResponse.text();
  assert.equal(ssrResponse.status, 200);
  assert.match(ssrHtml, /<h2>Ruang &#38; Fokus<\/h2>/);
  assert.match(ssrHtml, /⌖ Kampus &#60;Utama&#62;/);
  assert.match(ssrHtml, /class="place-grid"/);
  assert.doesNotMatch(ssrHtml, /fetch\("\/api\/places"\)/);

  apiUnavailable = true;
  const failedApiResponse = await fetch(`${baseUrl}/api/places`);
  assert.equal(failedApiResponse.status, 502);
  assert.match((await failedApiResponse.json()).detail, /tidak dapat dimuat/);

  const failedSsrResponse = await fetch(`${baseUrl}/ssr`);
  assert.equal(failedSsrResponse.status, 502);
  assert.match(await failedSsrResponse.text(), /API StudySpot tidak dapat dihubungi/);
});
