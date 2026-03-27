import { describe, it, expect, beforeEach, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import { useAuthStore } from "../auth";
import api from "../../api";

vi.mock("../../api");

describe("useAuthStore", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("starts logged out when no token in localStorage", () => {
    const store = useAuthStore();
    expect(store.isLoggedIn).toBe(false);
    expect(store.token).toBeNull();
    expect(store.user).toBeNull();
  });

  it("reads existing token from localStorage on init", () => {
    localStorage.setItem("token", "saved-token");
    const store = useAuthStore();
    expect(store.isLoggedIn).toBe(true);
    expect(store.token).toBe("saved-token");
  });

  it("login stores token and fetches user", async () => {
    api.post.mockResolvedValueOnce({ data: { access_token: "jwt-abc" } });
    api.get.mockResolvedValueOnce({
      data: { id: 1, email: "testi@example.com", name: "Testi" },
    });

    const store = useAuthStore();
    await store.login("testi@example.com", "salasana");

    expect(store.token).toBe("jwt-abc");
    expect(localStorage.getItem("token")).toBe("jwt-abc");
    expect(store.isLoggedIn).toBe(true);
    expect(store.user.email).toBe("testi@example.com");
  });

  it("logout clears token, user and localStorage", () => {
    localStorage.setItem("token", "old-token");
    const store = useAuthStore();
    store.token = "old-token";
    store.user = { id: 1, name: "Testi" };

    store.logout();

    expect(store.token).toBeNull();
    expect(store.user).toBeNull();
    expect(localStorage.getItem("token")).toBeNull();
    expect(store.isLoggedIn).toBe(false);
  });

  it("register calls POST /register with payload", async () => {
    api.post.mockResolvedValueOnce({ data: {} });
    const store = useAuthStore();
    const payload = {
      name: "Anna",
      email: "anna@example.com",
      password: "sana",
    };
    await store.register(payload);
    expect(api.post).toHaveBeenCalledWith("/register", payload);
  });

  it("fetchMe sets user from API response", async () => {
    api.get.mockResolvedValueOnce({
      data: { id: 2, name: "Matti", email: "matti@example.com" },
    });
    const store = useAuthStore();
    await store.fetchMe();
    expect(store.user).toEqual({
      id: 2,
      name: "Matti",
      email: "matti@example.com",
    });
  });
});
