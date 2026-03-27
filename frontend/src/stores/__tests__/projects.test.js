import { describe, it, expect, beforeEach, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import { useProjectsStore } from "../projects";
import api from "../../api";

vi.mock("../../api");

const sampleProjects = () => [
  { id: 1, name: "Projekti A", project_code: "PA-01" },
  { id: 2, name: "Projekti B", project_code: "PB-02" },
];

describe("useProjectsStore", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it("starts with an empty projects list", () => {
    const store = useProjectsStore();
    expect(store.projects).toEqual([]);
  });

  it("fetchProjects populates the list", async () => {
    api.get.mockResolvedValueOnce({ data: sampleProjects() });
    const store = useProjectsStore();
    await store.fetchProjects();
    expect(store.projects).toHaveLength(2);
    expect(store.projects[0].name).toBe("Projekti A");
  });

  it("createProject prepends the new project", async () => {
    api.get.mockResolvedValueOnce({ data: sampleProjects() });
    const newProject = { id: 3, name: "Uusi projekti", project_code: "UP-03" };
    api.post.mockResolvedValueOnce({ data: newProject });

    const store = useProjectsStore();
    await store.fetchProjects();
    await store.createProject({ name: "Uusi projekti", project_code: "UP-03" });

    expect(store.projects[0]).toEqual(newProject);
    expect(store.projects).toHaveLength(3);
  });

  it("updateProject replaces the project in the list", async () => {
    api.get.mockResolvedValueOnce({ data: sampleProjects() });
    const updated = { id: 1, name: "Päivitetty A", project_code: "PA-01" };
    api.put.mockResolvedValueOnce({ data: updated });

    const store = useProjectsStore();
    await store.fetchProjects();
    await store.updateProject(1, { name: "Päivitetty A" });

    const found = store.projects.find((p) => p.id === 1);
    expect(found.name).toBe("Päivitetty A");
  });

  it("deleteProject removes the project from the list", async () => {
    api.get.mockResolvedValueOnce({ data: sampleProjects() });
    api.delete.mockResolvedValueOnce({});

    const store = useProjectsStore();
    await store.fetchProjects();
    await store.deleteProject(1);

    expect(store.projects).toHaveLength(1);
    expect(store.projects.find((p) => p.id === 1)).toBeUndefined();
  });

  it("updateProject does nothing if id not found in list", async () => {
    api.get.mockResolvedValueOnce({ data: sampleProjects() });
    api.put.mockResolvedValueOnce({ data: { id: 99, name: "Ghost" } });

    const store = useProjectsStore();
    await store.fetchProjects();
    await store.updateProject(99, { name: "Ghost" });

    // List should be unchanged
    expect(store.projects).toHaveLength(2);
  });
});
