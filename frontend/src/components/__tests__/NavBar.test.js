import { describe, it, expect, beforeEach, vi } from "vitest";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";
import { createI18n } from "vue-i18n";
import fi from "../../locales/fi";
import NavBar from "../NavBar.vue";
import { useAuthStore } from "../../stores/auth";

// Stub child components that have external dependencies (icons, ConfirmModal)
vi.mock("../../stores/auth", () => ({
  useAuthStore: vi.fn(),
}));

const router = createRouter({
  history: createMemoryHistory(),
  routes: [
    { path: "/dashboard", component: { template: "<div/>" } },
    { path: "/projects/new", component: { template: "<div/>" } },
    { path: "/workcodes", component: { template: "<div/>" } },
    { path: "/stats", component: { template: "<div/>" } },
  ],
});

const i18n = createI18n({ legacy: false, locale: "fi", messages: { fi } });

function mountNavBar(user = null) {
  useAuthStore.mockReturnValue({
    user,
    isLoggedIn: !!user,
    logout: vi.fn(),
  });
  return mount(NavBar, {
    global: {
      plugins: [router, i18n],
      stubs: {
        LayoutDashboardIcon: true,
        FilePlusIcon: true,
        ListIcon: true,
        BarChart2Icon: true,
        UserIcon: true,
        LogOutIcon: true,
        MenuIcon: true,
        XIcon: true,
        ConfirmModal: true,
        RouterLink: { template: "<a><slot /></a>" },
      },
    },
  });
}

describe("NavBar", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it("renders the navbar", () => {
    const wrapper = mountNavBar();
    expect(wrapper.find("nav.navbar").exists()).toBe(true);
  });

  it("shows user name when user is logged in", () => {
    const wrapper = mountNavBar({ name: "Testi", surname: "Käyttäjä" });
    expect(wrapper.text()).toContain("Testi");
    expect(wrapper.text()).toContain("Käyttäjä");
  });

  it("does not show user name when user is null", () => {
    const wrapper = mountNavBar(null);
    // No user spans should contain a name
    const spans = wrapper.findAll(".navbar__name");
    spans.forEach((s) => expect(s.text().trim()).toBe(""));
  });

  it("shows the logout button", () => {
    const wrapper = mountNavBar({ name: "A", surname: "B" });
    expect(wrapper.text()).toContain("Kirjaudu ulos");
  });

  it("hamburger toggles menuOpen class", async () => {
    const wrapper = mountNavBar();
    const hamburger = wrapper.find(".navbar__hamburger");
    expect(hamburger.classes()).not.toContain("navbar__hamburger--open");
    await hamburger.trigger("click");
    expect(hamburger.classes()).toContain("navbar__hamburger--open");
  });

  it("clicking hamburger again closes the menu", async () => {
    const wrapper = mountNavBar();
    const hamburger = wrapper.find(".navbar__hamburger");
    await hamburger.trigger("click");
    await hamburger.trigger("click");
    expect(hamburger.classes()).not.toContain("navbar__hamburger--open");
  });
});
