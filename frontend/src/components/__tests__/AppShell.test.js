import { describe, it, expect, beforeEach, vi } from "vitest";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";
import { createI18n } from "vue-i18n";
import fi from "../../locales/fi";
import AppSidebar from "../AppSidebar.vue";
import AppTabBar from "../AppTabBar.vue";
import { useAuthStore } from "../../stores/auth";
import { useUiStore } from "../../stores/ui";

vi.mock("../../stores/auth", () => ({ useAuthStore: vi.fn() }));

const page = { template: "<div/>" };
function makeRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: ["/dashboard", "/workcodes", "/stats", "/projects/:id"].map(
      (path) => ({ path, component: page }),
    ),
  });
}

function mountWith(component, user) {
  useAuthStore.mockReturnValue({ user, isLoggedIn: !!user });
  const i18n = createI18n({ legacy: false, locale: "fi", messages: { fi } });
  return mount(component, {
    global: { plugins: [makeRouter(), i18n] },
  });
}

describe("AppSidebar", () => {
  beforeEach(() => setActivePinia(createPinia()));

  it("shows the main links", () => {
    const text = mountWith(AppSidebar, null).text();
    expect(text).toContain("Työpöytä");
    expect(text).toContain("Työkoodit");
    expect(text).toContain("Statistiikka");
  });

  it("shows the signed-in user with initials", () => {
    const w = mountWith(AppSidebar, {
      name: "Testi",
      surname: "Käyttäjä",
      email: "testi@example.com",
    });
    expect(w.text()).toContain("Testi Käyttäjä");
    expect(w.text()).toContain("testi@example.com");
    expect(w.find(".avatar").text()).toBe("TK");
  });

  it("emits logout from the logout button", async () => {
    const w = mountWith(AppSidebar, { name: "A", surname: "B", email: "" });
    const btn = w.findAll("button").find((b) => b.text() === "Kirjaudu ulos");
    await btn.trigger("click");
    expect(w.emitted("logout")).toHaveLength(1);
  });
});

describe("AppTabBar", () => {
  beforeEach(() => setActivePinia(createPinia()));

  it("has dashboard, stats, work codes and profile tabs", () => {
    const text = mountWith(AppTabBar, null).text();
    for (const label of ["Työpöytä", "Tilastot", "Työkoodit", "Profiili"]) {
      expect(text).toContain(label);
    }
  });

  it("opens the create sheet from the plus button", async () => {
    const w = mountWith(AppTabBar, null);
    await w.find(".tabbar__fab").trigger("click");
    expect(useUiStore().sheet).toBe("create");
  });

  it("opens the profile sheet from the profile tab", async () => {
    const w = mountWith(AppTabBar, null);
    const profile = w.findAll("button").find((b) => b.text() === "Profiili");
    await profile.trigger("click");
    expect(useUiStore().sheet).toBe("profile");
  });
});
