import { defineStore } from "pinia";
import api from "../api";

// Rounding as the server does it (services/timer.py): whole minutes, then the step
export function roundedMinutes(seconds, step = 0, mode = "nearest") {
  const minutes = seconds / 60;
  if (!step) return Math.round(minutes);
  if (mode === "up") return Math.max(0, Math.ceil(minutes / step - 1e-9) * step);
  return Math.floor(minutes / step + 0.5) * step;
}

// 3725 -> "1:02:05"
export function clock(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  return `${h}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

// The browser's location once, or null (refused, unavailable, or slow)
export function locate(timeout = 8000) {
  if (!navigator.geolocation) return Promise.resolve(null);
  return new Promise((resolve) => {
    navigator.geolocation.getCurrentPosition(
      (p) => resolve({ lat: p.coords.latitude, lng: p.coords.longitude, acc: p.coords.accuracy }),
      () => resolve(null),
      { enableHighAccuracy: true, timeout, maximumAge: 60000 },
    );
  });
}

// Worked seconds of the store's open run if stopped at `ms` (this clock): the server's
// count, then this clock; an earlier stop time leaves out what came after it
export function workedAt(s, ms) {
  const e = s.entry;
  if (!e) return 0;
  const nowServer = s.now + s.offset;
  const at = Math.min(ms + s.offset, nowServer);
  const sinceSync = (s.now - s.syncedAt) / 1000;
  if (e.status === "paused") {
    const pausedAt = Date.parse(e.paused_at);
    return Math.max(0, e.worked_seconds - Math.max(0, (pausedAt - at) / 1000));
  }
  return Math.max(0, e.worked_seconds + sinceSync - (nowServer - at) / 1000);
}

const LAST_PROJECT = "timer_last_project";

export const useTimerStore = defineStore("timer", {
  state: () => ({
    loaded: false,
    enabled: false,
    entry: null, // the open run
    projects: [], // where the timer can start, with each project's settings
    offset: 0, // server clock - this clock (ms)
    syncedAt: Date.now(), // when `entry` came from the server
    now: Date.now(),
    _tick: null,
  }),

  getters: {
    running: (s) => !!s.entry,
    paused: (s) => s.entry?.status === "paused",
    project: (s) => s.projects.find((p) => p.id === s.entry?.project_id) ?? null,
    // Worked seconds right now (the server's count, then this clock)
    workedSeconds: (s) => workedAt(s, s.now),
    lastProjectId: () => Number(localStorage.getItem(LAST_PROJECT)) || null,
  },

  actions: {
    _set(entry) {
      this.entry = entry;
      this.syncedAt = Date.now();
      if (entry?.server_now) this.offset = Date.parse(entry.server_now) - Date.now();
      this._clock();
    },
    _clock() {
      if (this.entry && !this._tick) {
        this._tick = setInterval(() => (this.now = Date.now()), 1000);
      } else if (!this.entry && this._tick) {
        clearInterval(this._tick);
        this._tick = null;
      }
      this.now = Date.now();
    },
    async load() {
      try {
        const { data } = await api.get("/timer");
        this.enabled = data.enabled;
        this.projects = data.projects;
        this._set(data.entry);
        this.loaded = true;
      } catch {
        // the app works without the timer
      }
    },
    async start(projectId, task = {}) {
      const p = this.projects.find((x) => x.id === projectId);
      const where = p?.timer_gps ? await locate() : null;
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "Europe/Helsinki";
      const { data } = await api.post("/timer/start", { project_id: projectId, tz, ...task, ...(where || {}) });
      localStorage.setItem(LAST_PROJECT, String(projectId));
      this._set(data);
    },
    async setTask(task) {
      this._set((await api.put("/timer/task", task)).data);
    },
    async pause() {
      this._set((await api.post("/timer/pause")).data);
    },
    async resume() {
      this._set((await api.post("/timer/resume")).data);
    },
    async stop({ stoppedAt = null, task = null } = {}) {
      const where = this.project?.timer_gps ? await locate() : null;
      const { data } = await api.post("/timer/stop", {
        stopped_at: stoppedAt,
        task,
        ...(where || {}),
      });
      this._set(null);
      return data;
    },
    async discard() {
      await api.post("/timer/discard");
      this._set(null);
    },
    reset() {
      this.$reset();
      this._clock();
    },
  },
});
