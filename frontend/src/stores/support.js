import { defineStore } from "pinia";
import api from "../api";
import { useAuthStore } from "./auth";
import { useNotificationsStore } from "./notifications";

const UNREAD_EVERY_MS = 60_000;

function form(fields, files = []) {
  const body = new FormData();
  for (const [k, v] of Object.entries(fields)) body.append(k, v);
  for (const f of files) body.append("files", f);
  return body;
}

// Support Room: the user's tickets, the admin inbox and the unread badges
export const useSupportStore = defineStore("support", {
  state: () => ({ unread: 0, adminUnread: 0, adminOpen: 0, _timer: null }),

  actions: {
    // ── user ──
    async tickets() {
      return (await api.get("/support/tickets")).data;
    },
    async create({ subject, category, body, files }) {
      return (await api.post("/support/tickets", form({ subject, category, body }, files))).data;
    },
    async ticket(id) {
      const data = (await api.get(`/support/tickets/${id}`)).data;
      this.refreshUnread();
      return data;
    },
    async reply(id, { body, files }) {
      return (await api.post(`/support/tickets/${id}/messages`, form({ body }, files))).data;
    },
    async close(id) {
      return (await api.post(`/support/tickets/${id}/close`)).data;
    },

    // ── admin ──
    async inbox(params) {
      return (await api.get("/admin/support/tickets", { params })).data;
    },
    async adminTicket(id) {
      const data = (await api.get(`/admin/support/tickets/${id}`)).data;
      this.refreshUnread();
      return data;
    },
    async adminReply(id, { body, files }) {
      return (await api.post(`/admin/support/tickets/${id}/messages`, form({ body }, files))).data;
    },
    async setStatus(id, status) {
      return (await api.post(`/admin/support/tickets/${id}/status`, { status })).data;
    },
    async canned() {
      return (await api.get("/admin/support/canned")).data;
    },
    async saveCanned({ id, title, body }) {
      return id
        ? (await api.put(`/admin/support/canned/${id}`, { title, body })).data
        : (await api.post("/admin/support/canned", { title, body })).data;
    },
    async deleteCanned(id) {
      await api.delete(`/admin/support/canned/${id}`);
    },

    // ── badges ──
    async refreshUnread() {
      const auth = useAuthStore();
      if (!auth.isLoggedIn || !auth.user) return;
      useNotificationsStore().refreshCount();
      try {
        this.unread = (await api.get("/support/unread")).data.count;
        if (auth.user.is_admin) {
          const { data } = await api.get("/admin/support/unread");
          this.adminUnread = data.count;
          this.adminOpen = data.open;
        }
      } catch {
        // offline or signed out: keep the last numbers
      }
    },
    startPolling() {
      if (this._timer) return;
      this.refreshUnread();
      this._timer = setInterval(() => {
        if (document.visibilityState === "visible") this.refreshUnread();
      }, UNREAD_EVERY_MS);
      window.addEventListener("focus", this._onFocus);
    },
    stopPolling() {
      clearInterval(this._timer);
      this._timer = null;
      window.removeEventListener("focus", this._onFocus);
      this.unread = 0;
      this.adminUnread = 0;
      this.adminOpen = 0;
      useNotificationsStore().reset();
    },
    _onFocus() {
      useSupportStore().refreshUnread();
    },
  },
});
