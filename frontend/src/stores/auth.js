import { defineStore } from "pinia";
import api from "../api";
import { useFirmsStore } from "./firms";

const REMEMBER_EXPIRY_DAYS = 14;
const REMEMBER_KEY = "token_expiry";

function loadToken() {
  const token = localStorage.getItem("token");
  if (!token) return null;
  const expiry = localStorage.getItem(REMEMBER_KEY);
  // If an expiry is set (remember me was checked), validate it
  if (expiry) {
    if (Date.now() > parseInt(expiry, 10)) {
      localStorage.removeItem("token");
      localStorage.removeItem(REMEMBER_KEY);
      return null;
    }
  }
  return token;
}

export const useAuthStore = defineStore("auth", {
  state: () => ({
    user: null,
    token: loadToken(),
  }),

  getters: {
    isLoggedIn: (state) => !!state.token,
  },

  actions: {
    async login(email, password, remember = false) {
      const { data } = await api.post("/login", { email, password });
      this.token = data.access_token;
      if (remember) {
        const expiry = Date.now() + REMEMBER_EXPIRY_DAYS * 24 * 60 * 60 * 1000;
        localStorage.setItem("token", data.access_token);
        localStorage.setItem(REMEMBER_KEY, String(expiry));
      } else {
        localStorage.setItem("token", data.access_token);
        localStorage.removeItem(REMEMBER_KEY);
      }
      await this.fetchMe();
    },

    async register(payload) {
      await api.post("/register", payload);
    },

    async fetchMe() {
      const { data } = await api.get("/me");
      this.user = data;
    },

    async updateMe(changes) {
      const { data } = await api.patch("/me", changes);
      this.user = data;
      // Company details or role may create or rename the user's firm on the server
      if (["company_name", "business_id", "role"].some((k) => k in changes)) {
        useFirmsStore().loadMine().catch(() => {});
      }
    },

    // Changing an existing role is confirmed with the password; the firm list may change too
    async changeRole(role, password, acceptLiability = false) {
      const { data } = await api.post("/me/role", { role, password, accept_liability: acceptLiability });
      this.user = data;
      useFirmsStore().loadMine().catch(() => {});
    },

    async changePassword(currentPassword, newPassword) {
      await api.post("/me/password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
    },

    async changeEmail(newEmail, password) {
      const { data } = await api.post("/me/email", { new_email: newEmail, password });
      this.user = data;
    },

    // Downloads everything stored about the user as a JSON file
    async exportData() {
      const res = await api.get("/me/export", { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `donego-export-${new Date().toISOString().slice(0, 10)}.json`;
      link.click();
      URL.revokeObjectURL(url);
    },

    async uploadAvatar(file) {
      const body = new FormData();
      body.append("file", file);
      const { data } = await api.put("/me/avatar", body);
      this.user = data;
    },

    async removeAvatar() {
      const { data } = await api.delete("/me/avatar");
      this.user = data;
    },

    async deleteAccount(password) {
      await api.post("/me/delete", { password });
      this.logout();
    },

    logout() {
      this.token = null;
      this.user = null;
      localStorage.removeItem("token");
      localStorage.removeItem(REMEMBER_KEY);
    },
  },
});
