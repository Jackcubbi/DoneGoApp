import { defineStore } from "pinia";
import api from "../api";

// Public app settings: registration open/closed, announcement banner
export const useAppConfigStore = defineStore("appConfig", {
  state: () => ({ loaded: false, registrationOpen: true, announcement: null }),
  actions: {
    async load(force = false) {
      if (this.loaded && !force) return;
      try {
        const { data } = await api.get("/app-config");
        this.registrationOpen = data.registration_open;
        this.announcement = data.announcement;
        this.loaded = true;
      } catch {
        // keep defaults: the app works without it
      }
    },
  },
});
