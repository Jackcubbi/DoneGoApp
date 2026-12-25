import { defineStore } from "pinia";
import api from "../api";
import { downloadLink } from "../utils/download";

export const MANAGE = ["owner"]; // only the owner runs a firm for now

async function download(url, fallbackName) {
  const res = await api.get(url, { responseType: "blob" });
  const match = /filename="([^"]+)"/.exec(res.headers["content-disposition"] || "");
  const href = URL.createObjectURL(res.data);
  const a = document.createElement("a");
  a.href = href;
  a.download = match?.[1] || fallbackName;
  a.click();
  URL.revokeObjectURL(href);
}

// Firms: my memberships and invites, and the firm area for owners and managers
export const useFirmsStore = defineStore("firms", {
  state: () => ({ mine: null }),

  getters: {
    firms: (s) => s.mine?.firms ?? [],
    invites: (s) => s.mine?.invites ?? [],
    // Firms this user runs; a paused firm (owner switched to a worker role) is not opened
    managed: (s) =>
      (s.mine?.firms ?? []).filter((f) => f.my_status === "active" && MANAGE.includes(f.my_role) && !f.paused),
  },

  actions: {
    async loadMine() {
      this.mine = (await api.get("/firms/mine")).data;
      return this.mine;
    },
    reset() {
      this.mine = null;
    },

    // ── membership ──
    async create(payload) {
      const firm = (await api.post("/firms", payload)).data;
      await this.loadMine();
      return firm;
    },
    async joinPreview(code) {
      return (await api.get(`/firms/join/${encodeURIComponent(code)}`)).data;
    },
    async join(code) {
      const data = (await api.post(`/firms/join/${encodeURIComponent(code)}`)).data;
      await this.loadMine();
      return data;
    },
    async requestJoin(id) {
      const data = (await api.post(`/firms/${id}/request`)).data;
      await this.loadMine();
      return data;
    },
    async people(id, q) {
      return (await api.get(`/firms/${id}/people`, { params: { q } })).data;
    },
    async inviteUser(id, userId, role) {
      return (await api.post(`/firms/${id}/invites`, { user_id: userId, role })).data;
    },
    async acceptInvite(id) {
      await api.post(`/firms/invites/${id}/accept`);
      await this.loadMine();
    },
    async declineInvite(id) {
      await api.post(`/firms/invites/${id}/decline`);
      await this.loadMine();
    },
    async leave(id) {
      await api.post(`/firms/${id}/leave`);
      await this.loadMine();
    },

    // ── firm area ──
    async firm(id) {
      return (await api.get(`/firms/${id}`)).data;
    },
    async overview(id) {
      return (await api.get(`/firms/${id}/overview`)).data;
    },
    async update(id, payload) {
      const data = (await api.put(`/firms/${id}`, payload)).data;
      await this.loadMine();
      return data;
    },
    async remove(id) {
      await api.delete(`/firms/${id}`);
      await this.loadMine();
    },
    async transfer(id, userId) {
      const data = (await api.post(`/firms/${id}/transfer`, { user_id: userId })).data;
      await this.loadMine();
      return data;
    },
    async rotateCode(id) {
      return (await api.post(`/firms/${id}/invite-code/rotate`)).data;
    },
    async setTimer(id, on) {
      return api.put(`/firms/${id}/timer`, { timer_enabled: on });
    },
    async liveTimers(id) {
      return (await api.get(`/firms/${id}/timers/live`)).data;
    },
    async setJoinOpen(id, open) {
      return (await api.put(`/firms/${id}/join-open`, { join_open: open })).data;
    },
    async members(id) {
      return (await api.get(`/firms/${id}/members`)).data;
    },
    async invite(id, email, role) {
      return (await api.post(`/firms/${id}/invites`, { email, role })).data;
    },
    async cancelInvite(id, inviteId) {
      await api.delete(`/firms/${id}/invites/${inviteId}`);
    },
    async approve(id, userId) {
      await api.post(`/firms/${id}/members/${userId}/approve`);
    },
    async setRole(id, userId, role) {
      await api.put(`/firms/${id}/members/${userId}/role`, { role });
    },
    async removeMember(id, userId) {
      await api.delete(`/firms/${id}/members/${userId}`);
    },

    // ── projects and reports ──
    async projects(id) {
      return (await api.get(`/firms/${id}/projects`)).data;
    },
    async createProject(id, payload) {
      return (await api.post(`/firms/${id}/projects`, payload)).data;
    },
    async assign(id, projectId, userIds) {
      return (await api.put(`/firms/${id}/projects/${projectId}/members`, { user_ids: userIds })).data;
    },
    async reports(id, params) {
      return (await api.get(`/firms/${id}/reports`, { params })).data;
    },
    async report(id, reportId) {
      return (await api.get(`/firms/${id}/reports/${reportId}`)).data;
    },
    async approveReport(id, reportId) {
      return (await api.post(`/firms/${id}/reports/${reportId}/approve`)).data;
    },
    async returnReport(id, reportId, comment) {
      return (await api.post(`/firms/${id}/reports/${reportId}/return`, { comment })).data;
    },
    async forward(id, reportId) {
      return (await api.post(`/firms/${id}/reports/${reportId}/forward`)).data;
    },
    // The chosen reports as one ZIP (a PDF each + yhteenveto.csv): { ids: "1,2" } or { all: true, ...filter }
    reportsArchive(id, params, prices = true) {
      const query = Object.fromEntries(Object.entries({ ...params, prices }).filter(([, v]) => v !== undefined));
      return downloadLink(`/firms/${id}/reports/archive`, query);
    },
    reportPdf(id, reportId, prices = true) {
      return downloadLink(`/firms/${id}/reports/${reportId}/pdf`, { prices });
    },
    async summary(id, year, week) {
      return (await api.get(`/firms/${id}/summary`, { params: { year, week } })).data;
    },
    summaryCsv(id, year, week) {
      return download(`/firms/${id}/summary?year=${year}&week=${week}&format=csv`, `viikko-${week}-${year}.csv`);
    },

    // ── subcontracting ──
    async sites(id) {
      return (await api.get(`/firms/${id}/sites`)).data;
    },
    async inviteSub(id, projectId, businessId) {
      return (await api.post(`/firms/${id}/projects/${projectId}/subcontractors`, { business_id: businessId })).data;
    },
    async acceptSite(id, linkId) {
      return (await api.post(`/firms/${id}/sites/${linkId}/accept`)).data;
    },
    async declineSite(id, linkId) {
      await api.post(`/firms/${id}/sites/${linkId}/decline`);
    },
    async endSite(id, linkId) {
      await api.post(`/firms/${id}/sites/${linkId}/end`);
    },
    async incoming(id, params) {
      return (await api.get(`/firms/${id}/incoming`, { params })).data;
    },
    async incomingReport(id, reportId) {
      return (await api.get(`/firms/${id}/incoming/${reportId}`)).data;
    },
    async acceptIncoming(id, reportId) {
      return (await api.post(`/firms/${id}/incoming/${reportId}/accept`)).data;
    },
    async returnIncoming(id, reportId, comment) {
      return (await api.post(`/firms/${id}/incoming/${reportId}/return`, { comment })).data;
    },
    incomingPdf(id, reportId) {
      return downloadLink(`/firms/${id}/incoming/${reportId}/pdf`);
    },
  },
});
