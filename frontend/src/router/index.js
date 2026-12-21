import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "../stores/auth";

const routes = [
  {
    path: "/",
    component: () => import("../views/LandingPageView.vue"),
    meta: { public: true },
  },
  {
    path: "/landing",
    redirect: "/",
  },
  {
    path: "/privacy",
    component: () => import("../views/GDPRView.vue"),
    meta: { public: true },
  },
  {
    path: "/guide",
    component: () => import("../views/GuideView.vue"),
    meta: { public: true },
  },
  {
    path: "/login",
    component: () => import("../views/LoginView.vue"),
    meta: { guest: true },
  },
  {
    path: "/register",
    component: () => import("../views/RegisterView.vue"),
    meta: { guest: true },
  },
  {
    path: "/dashboard",
    component: () => import("../views/DashboardView.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/reports/:id/view",
    component: () => import("../views/ReportViewView.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/reports/new",
    component: () => import("../views/ReportEditView.vue"),
    meta: { requiresAuth: true, hideTabbar: true },
  },
  {
    path: "/reports/:id/edit",
    component: () => import("../views/ReportEditView.vue"),
    meta: { requiresAuth: true, hideTabbar: true },
  },
  {
    path: "/workcodes",
    component: () => import("../views/WorkCodesView.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/stats",
    component: () => import("../views/StatsView.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/reset-password",
    component: () => import("../views/ResetPasswordView.vue"),
    meta: { public: true },
  },
  {
    path: "/admin",
    component: () => import("../views/admin/AdminLayout.vue"),
    meta: { requiresAuth: true, requiresAdmin: true },
    children: [
      { path: "", component: () => import("../views/admin/AdminOverview.vue") },
      { path: "users", component: () => import("../views/admin/AdminUsers.vue") },
      { path: "users/:id", component: () => import("../views/admin/AdminUser.vue") },
      { path: "settings", component: () => import("../views/admin/AdminSettings.vue") },
      { path: "support", component: () => import("../views/admin/AdminSupport.vue") },
      { path: "support/canned", component: () => import("../views/admin/AdminCanned.vue") },
      { path: "support/:id(\\d+)", component: () => import("../views/admin/AdminSupportTicket.vue") },
      { path: "audit", component: () => import("../views/admin/AdminAudit.vue") },
    ],
  },
  {
    path: "/support",
    component: () => import("../views/SupportView.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/support/new",
    component: () => import("../views/SupportNewView.vue"),
    meta: { requiresAuth: true, hideTabbar: true },
  },
  {
    path: "/support/:id(\\d+)",
    component: () => import("../views/SupportTicketView.vue"),
    meta: { requiresAuth: true, hideTabbar: true },
  },
  {
    path: "/settings",
    component: () => import("../views/SettingsView.vue"),
    meta: { requiresAuth: true, hideTabbar: true },
  },
  {
    path: "/projects/new",
    component: () => import("../views/ProjectNewView.vue"),
    meta: { requiresAuth: true, hideTabbar: true },
  },
  {
    path: "/projects/:id/edit",
    component: () => import("../views/ProjectEditView.vue"),
    meta: { requiresAuth: true, hideTabbar: true },
  },
  {
    path: "/projects/:id",
    component: () => import("../views/ProjectView.vue"),
    meta: { requiresAuth: true },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, _from, saved) {
    if (saved) return saved;
    // In-page links such as /#features (landing page)
    if (to.hash) return { el: to.hash, behavior: "smooth" };
    return { top: 0 };
  },
});

router.beforeEach(async (to, _from, next) => {
  const auth = useAuthStore();
  if (to.meta.requiresAuth && !auth.isLoggedIn) return next("/login");
  if (to.meta.guest && auth.isLoggedIn) return next("/dashboard");
  if (to.meta.requiresAdmin) {
    if (!auth.user) {
      try {
        await auth.fetchMe();
      } catch {
        return next("/login");
      }
    }
    if (!auth.user?.is_admin) return next("/dashboard");
  }
  next();
});

export default router;
