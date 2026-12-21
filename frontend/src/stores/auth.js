import { defineStore } from "pinia";
import api from "../api";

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
    },

    logout() {
      this.token = null;
      this.user = null;
      localStorage.removeItem("token");
      localStorage.removeItem(REMEMBER_KEY);
    },
  },
});
