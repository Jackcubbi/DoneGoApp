import { defineStore } from "pinia";
import api from "../api";

// Where each notification leads
export function notificationLink(n) {
  const d = n.data || {};
  switch (n.type) {
    case "firm_invite":
    case "removed_from_firm":
    case "firm_deleted":
      return "/settings#firms";
    case "join_request":
    case "invite_accepted":
    case "member_left":
      return `/firm/${d.org_id}/members`;
    case "join_approved":
      return "/dashboard";
    case "project_assigned":
      return `/projects/${d.project_id}`;
    case "report_submitted":
    case "contractor_accepted":
    case "contractor_returned":
      return `/firm/${d.org_id}/reports/${d.report_id}`;
    case "report_approved":
    case "report_returned":
      return `/reports/${d.report_id}/view`;
    case "site_invite":
    case "site_accepted":
      return `/firm/${d.org_id}/partners`;
    case "report_forwarded":
      return `/firm/${d.org_id}/incoming/${d.report_id}`;
    case "timer_start":
    case "timer_stop":
      return "/dashboard";
    case "firm_transferred":
      return `/firm/${d.org_id}/settings`;
    default:
      return "/dashboard";
  }
}

export const useNotificationsStore = defineStore("notifications", {
  state: () => ({ count: 0, items: [] }),

  actions: {
    async refreshCount() {
      try {
        this.count = (await api.get("/notifications/count")).data.count;
      } catch {
        // keep the last number
      }
    },
    async load() {
      this.items = (await api.get("/notifications")).data;
      return this.items;
    },
    async markRead(ids = null) {
      await api.post("/notifications/read", { ids });
      const set = ids ? new Set(ids) : null;
      this.items = this.items.map((n) => (!set || set.has(n.id) ? { ...n, read: true } : n));
      this.count = ids ? Math.max(0, this.count - ids.length) : 0;
    },
    reset() {
      this.count = 0;
      this.items = [];
    },
  },
});
