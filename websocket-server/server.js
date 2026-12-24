require("dotenv").config({
  path: require("node:path").resolve(__dirname, "../.env"),
});

const http = require("node:http");
const { Server } = require("socket.io");
const { createPageHandler } = require("./pages");

function log(level, event, details = {}) {
  const entry = {
    timestamp: new Date().toISOString(),
    level,
    event,
    ...details,
  };
  console[level === "error" ? "error" : "log"](JSON.stringify(entry));
}

function createRealtimeServer(options = {}) {
  const apiBaseUrl = (options.apiBaseUrl || process.env.API_BASE_URL || "http://127.0.0.1:8000")
    .replace(/\/$/, "");
  const pollIntervalMs = options.pollIntervalMs || 5000;
  const corsOrigins = options.corsOrigins || (process.env.CORS_ORIGINS || "http://localhost:3000,http://localhost:5173,http://localhost:5500,http://127.0.0.1:5500")
    .split(",")
    .map((origin) => origin.trim())
    .filter(Boolean);
  const httpServer = http.createServer(createPageHandler(getJson));
  const io = new Server(httpServer, {
    cors: {
      origin: corsOrigins,
      methods: ["GET", "POST"],
    },
  });
  const snapshots = new Map();
  let previousSeats = new Map();
  let hasInitialSnapshot = false;
  let interval = null;
  let polling = false;

  async function getJson(path) {
    const response = await fetch(`${apiBaseUrl}${path}`, {
      signal: AbortSignal.timeout(4500),
    });
    if (!response.ok) {
      throw new Error(`StudySpot API returned HTTP ${response.status} for ${path}`);
    }
    return response.json();
  }

  async function publishSnapshot() {
    if (polling) return;
    polling = true;
    io.emit("server_push", {
      timestamp: new Date().toISOString(),
      message: `Pembaruan berkala, ${io.engine.clientsCount} pengguna online`,
      connected_clients: io.engine.clientsCount,
    });
    try {
      const places = await getJson("/places");
      if (!Array.isArray(places)) {
        throw new Error("StudySpot API response for /places must be an array");
      }

      const now = new Date().toISOString();
      const currentSeats = new Map();
      const nextSnapshots = await Promise.all(places.map(async (place) => {
        const seats = await getJson(`/places/${encodeURIComponent(place.id)}/seats`);
        if (!Array.isArray(seats)) {
          throw new Error(`StudySpot API response for place ${place.id} must be an array`);
        }

        const occupied = seats.filter((seat) => seat.status === "occupied").length;
        const snapshot = {
          place_id: place.id,
          timestamp: now,
          monitoring_scope: "StudySpot check-ins only; not physical occupancy",
          total_seats: seats.length,
          occupied_seats: occupied,
          available_seats: seats.length - occupied,
          seats: seats.map(({ id, seat_number, status }) => ({
            seat_id: id,
            seat_number,
            status,
          })),
        };
        snapshots.set(String(place.id), snapshot);
        for (const seat of snapshot.seats) {
          currentSeats.set(`${place.id}:${seat.seat_id}`, {
            place_id: place.id,
            ...seat,
          });
        }
        return snapshot;
      }));

      if (hasInitialSnapshot) {
        for (const [key, seat] of currentSeats) {
          const previous = previousSeats.get(key);
          if (previous && previous.status !== seat.status) {
            io.to(`place:${seat.place_id}`).emit("activity_update", {
              activity: "SEAT_STATUS_CHANGED",
              seat_id: seat.seat_id,
              previous_status: previous.status,
              status: seat.status,
              timestamp: now,
            });
          }
        }
      }
      previousSeats = currentSeats;
      hasInitialSnapshot = true;

      for (const snapshot of nextSnapshots) {
        const room = `place:${snapshot.place_id}`;
        io.to(room).emit("seat_update", {
          place_id: snapshot.place_id,
          seats: snapshot.seats,
          timestamp: snapshot.timestamp,
        });
        io.to(room).emit("occupancy_update", {
          place_id: snapshot.place_id,
          total_seats: snapshot.total_seats,
          occupied_seats: snapshot.occupied_seats,
          available_seats: snapshot.available_seats,
          timestamp: snapshot.timestamp,
        });
        io.to(room).emit("live_update", snapshot);
      }
    } catch (error) {
      log("error", "snapshot_poll_failed", { message: error.message });
    } finally {
      polling = false;
    }
  }

  io.on("connection", (socket) => {
    io.emit("online_users", {
      count: io.engine.clientsCount,
      timestamp: new Date().toISOString(),
    });

    socket.on("join_place", (placeId) => {
      const id = Number(placeId);
      if (!Number.isSafeInteger(id) || id <= 0) {
        socket.emit("error", { message: "place_id harus berupa bilangan bulat positif" });
        return;
      }
      const room = `place:${id}`;
      socket.join(room);
      const snapshot = snapshots.get(String(id));
      if (snapshot) {
        socket.emit("live_update", snapshot);
      } else {
        void publishSnapshot();
      }
    });

    socket.on("leave_place", (placeId) => {
      const id = Number(placeId);
      if (Number.isSafeInteger(id) && id > 0) {
        socket.leave(`place:${id}`);
      }
    });

    socket.on("disconnect", () => {
      // Socket.IO memicu event disconnect sebelum hitungan engine diperbarui.
      const activeClients = Math.max(0, io.engine.clientsCount - 1);
      io.emit("online_users", {
        count: activeClients,
        timestamp: new Date().toISOString(),
      });
    });
  });

  function start(port = Number(process.env.PORT || 3001), host = "0.0.0.0") {
    return new Promise((resolve, reject) => {
      httpServer.once("error", reject);
      httpServer.listen(port, host, () => {
        httpServer.removeListener("error", reject);
        interval = setInterval(() => void publishSnapshot(), pollIntervalMs);
        void publishSnapshot();
        resolve(httpServer.address());
      });
    });
  }

  function stop() {
    if (interval) {
      clearInterval(interval);
      interval = null;
    }
    return new Promise((resolve) => io.close(resolve));
  }

  return { io, httpServer, start, stop, publishSnapshot };
}

if (require.main === module) {
  const realtimeServer = createRealtimeServer();
  realtimeServer.start().then((address) => {
    log("info", "socket_server_started", { address });
  }).catch((error) => {
    log("error", "socket_server_start_failed", { message: error.message });
    process.exitCode = 1;
  });
}

module.exports = { createRealtimeServer };
