const assert = require("node:assert/strict");
const http = require("node:http");
const { once } = require("node:events");
const test = require("node:test");
const { io: createClient } = require("socket.io-client");

const { createRealtimeServer } = require("../server");

function listen(server) {
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve(server.address()));
  });
}

test("two clients receive live seat snapshots and online counts", async (t) => {
  let seats = [
    { id: 1, seat_number: "A1", status: "available" },
    { id: 2, seat_number: "A2", status: "occupied" },
  ];
  const apiServer = http.createServer((request, response) => {
    response.setHeader("content-type", "application/json");
    if (request.url === "/places") {
      response.end(JSON.stringify([{ id: 7 }]));
      return;
    }
    if (request.url === "/places/7/seats") {
      response.end(JSON.stringify(seats));
      return;
    }
    response.writeHead(404).end();
  });
  const apiAddress = await listen(apiServer);
  const realtime = createRealtimeServer({
    apiBaseUrl: `http://127.0.0.1:${apiAddress.port}`,
    pollIntervalMs: 100,
    corsOrigins: ["*"],
  });
  const address = await realtime.start(0, "127.0.0.1");
  const url = `http://127.0.0.1:${address.port}`;
  const first = createClient(url, { transports: ["websocket"], reconnection: false });
  const second = createClient(url, { transports: ["websocket"], reconnection: false });
  const onlineCounts = [];
  first.on("online_users", (payload) => onlineCounts.push(payload.count));
  const onlineTwo = new Promise((resolve) => {
    first.on("online_users", function onOnline(payload) {
      if (payload.count === 2) {
        first.off("online_users", onOnline);
        resolve(payload.count);
      }
    });
  });
  t.after(async () => {
    first.close();
    second.close();
    await realtime.stop();
    await new Promise((resolve) => apiServer.close(resolve));
  });

  await Promise.all([once(first, "connect"), once(second, "connect")]);
  const firstLive = once(first, "live_update");
  const secondLive = once(second, "live_update");
  first.emit("join_place", 7);
  second.emit("join_place", 7);

  const [[firstSnapshot], [secondSnapshot]] = await Promise.all([firstLive, secondLive]);
  assert.equal(firstSnapshot.place_id, 7);
  assert.equal(secondSnapshot.occupied_seats, 1);
  assert.equal(secondSnapshot.available_seats, 1);
  assert.match(secondSnapshot.monitoring_scope, /not physical occupancy/);

  assert.equal(await onlineTwo, 2);

  seats = [{ id: 1, seat_number: "A1", status: "occupied" }];
  const activity = once(first, "activity_update");
  await realtime.publishSnapshot();
  const [change] = await activity;
  assert.equal(change.activity, "SEAT_STATUS_CHANGED");
  assert.equal(change.seat_id, 1);
  assert.ok(onlineCounts.includes(2));
});

test("online count decreases on disconnect and periodic push reaches both clients", async (t) => {
  const apiServer = http.createServer((request, response) => {
    response.setHeader("content-type", "application/json");
    if (request.url === "/places") {
      response.end(JSON.stringify([]));
      return;
    }
    response.writeHead(404).end();
  });
  const apiAddress = await listen(apiServer);
  const realtime = createRealtimeServer({
    apiBaseUrl: `http://127.0.0.1:${apiAddress.port}`,
    pollIntervalMs: 100,
    corsOrigins: ["*"],
  });
  const address = await realtime.start(0, "127.0.0.1");
  const url = `http://127.0.0.1:${address.port}`;
  const first = createClient(url, { transports: ["websocket"], reconnection: false });
  const second = createClient(url, { transports: ["websocket"], reconnection: false });

  t.after(async () => {
    first.close();
    second.close();
    await realtime.stop();
    await new Promise((resolve) => apiServer.close(resolve));
  });

  const firstOnlineTwo = new Promise((resolve) => {
    first.on("online_users", function onCount(payload) {
      if (payload.count === 2) {
        first.off("online_users", onCount);
        resolve(payload);
      }
    });
  });
  const firstPush = once(first, "server_push");
  const secondPush = once(second, "server_push");
  await Promise.all([once(first, "connect"), once(second, "connect")]);
  const onlineTwo = await firstOnlineTwo;
  assert.equal(onlineTwo.count, 2);
  assert.ok(onlineTwo.timestamp);
  const [[pushOne], [pushTwo]] = await Promise.all([firstPush, secondPush]);
  assert.equal(pushOne.connected_clients, 2);
  assert.equal(pushTwo.connected_clients, 2);
  assert.ok(pushOne.timestamp);
  assert.equal(pushOne.timestamp, pushTwo.timestamp);

  const onlineOne = new Promise((resolve) => {
    first.on("online_users", function onCount(payload) {
      if (payload.count === 1) {
        first.off("online_users", onCount);
        resolve(payload);
      }
    });
  });
  second.disconnect();
  const remaining = await onlineOne;
  assert.equal(remaining.count, 1);
  assert.ok(remaining.timestamp);
});
