import { defineStore } from "pinia";

// Which bottom sheet is open: null | "create" | "profile"
export const useUiStore = defineStore("ui", {
  state: () => ({ sheet: null }),
  actions: {
    open(name) {
      this.sheet = name;
    },
    close() {
      this.sheet = null;
    },
  },
});
