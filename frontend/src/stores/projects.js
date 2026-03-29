import { defineStore } from "pinia";
import api from "../api";
import { useReportsStore } from "./reports";

export const useProjectsStore = defineStore("projects", {
  state: () => ({
    projects: [],
  }),

  actions: {
    async fetchProjects() {
      const { data } = await api.get("/projects");
      this.projects = data;
    },

    async createProject(payload) {
      const { data } = await api.post("/projects", payload);
      this.projects.unshift(data);
      return data;
    },

    async updateProject(id, payload) {
      const { data } = await api.put(`/projects/${id}`, payload);
      const idx = this.projects.findIndex((p) => p.id === id);
      if (idx !== -1) this.projects[idx] = data;
      return data;
    },

    async deleteProject(id) {
      await api.delete(`/projects/${id}`);
      this.projects = this.projects.filter((p) => p.id !== id);
      // Purge reports that belonged to this project from the reports store cache.
      // The backend already deleted them; keep the frontend in sync.
      const reportsStore = useReportsStore();
      reportsStore.reports = reportsStore.reports.filter(
        (r) => r.project_id !== id,
      );
    },
  },
});
