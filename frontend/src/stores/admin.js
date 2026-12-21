import { defineStore } from "pinia";
import api from "../api";

// Platform admin: overview, users, app settings and audit log
export const useAdminStore = defineStore("admin", {
  actions: {
    async overview() {
      return (await api.get("/admin/overview")).data;
    },
    async users(params) {
      return (await api.get("/admin/users", { params })).data;
    },
    async user(id) {
      return (await api.get(`/admin/users/${id}`)).data;
    },
    async block(id, blocked) {
      await api.post(`/admin/users/${id}/${blocked ? "block" : "unblock"}`);
    },
    async setAdmin(id, isAdmin) {
      await api.post(`/admin/users/${id}/admin`, { is_admin: isAdmin });
    },
    async remove(id) {
      await api.delete(`/admin/users/${id}`);
    },
    async resetLink(id) {
      const { data } = await api.post(`/admin/users/${id}/reset-link`);
      return { ...data, url: `${window.location.origin}${data.path}` };
    },
    async exportUser(id) {
      const res = await api.get(`/admin/users/${id}/export`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `donego-export-user${id}-${new Date().toISOString().slice(0, 10)}.json`;
      link.click();
      URL.revokeObjectURL(url);
    },
    async settings() {
      return (await api.get("/admin/settings")).data;
    },
    async saveSettings(changes) {
      return (await api.put("/admin/settings", changes)).data;
    },
    async audit(params) {
      return (await api.get("/admin/audit", { params })).data;
    },
  },
});
