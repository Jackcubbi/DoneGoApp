<template>
  <div v-if="notFound" class="card empty">
    <p>{{ t("projectForm.notFound") }}</p>
    <RouterLink to="/dashboard" class="btn btn--outline">
      {{ t("projectForm.backToHome") }}
    </RouterLink>
  </div>

  <ProjectForm
    v-else
    :title="t('projectForm.titleEdit')"
    :submit-label="t('projectForm.saveChanges')"
    :back-to="`/projects/${projectId}`"
    :back-label="project?.name || t('projectForm.backToProject')"
    :initial="initial"
    :hours="hours"
    :saving="saving"
    :error="error"
    :prices-link="`/projects/${projectId}/prices`"
    @submit="save"
  >
    <template #extra>
      <TimerSettings v-if="timerSettings" v-model="timerSettings" />
    </template>
  </ProjectForm>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { useProjectsStore } from "../stores/projects";
import { useReportsStore } from "../stores/reports";
import ProjectForm from "../components/ProjectForm.vue";
import TimerSettings from "../components/TimerSettings.vue";
import api from "../api";
import { totals } from "../utils/format";

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const store = useProjectsStore();
const reportsStore = useReportsStore();

const projectId = computed(() => parseInt(route.params.id));
const project = computed(() =>
  store.projects.find((p) => p.id === projectId.value),
);

const saving = ref(false);
const error = ref("");
const notFound = ref(false);
const initial = ref({});
// The timer settings of the project (only its managers get them)
const timerSettings = ref(null);

// Hours logged on this project, for the earnings preview
const hours = computed(
  () =>
    totals(
      reportsStore.reports.filter((r) => r.project_id === projectId.value),
    ).hours,
);

async function save(payload) {
  saving.value = true;
  error.value = "";
  try {
    await store.updateProject(projectId.value, payload);
    if (timerSettings.value) {
      await api.put(`/timer/projects/${projectId.value}/settings`, {
        ...timerSettings.value,
        remind_start: timerSettings.value.remind_start || null,
        remind_stop: timerSettings.value.remind_stop || null,
      });
    }
    router.replace(`/projects/${projectId.value}`);
  } catch (e) {
    error.value = e.response?.data?.detail || t("projectForm.errorSave");
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  await Promise.all([
    store.fetchProjects(),
    reportsStore.reports.length ? null : reportsStore.fetchReports(),
  ]);
  const p = project.value;
  if (!p) {
    notFound.value = true;
    return;
  }
  if (p.can_manage !== false) {
    api.get(`/timer/projects/${p.id}/settings`)
      .then(({ data }) => (timerSettings.value = { ...data, remind_start: data.remind_start || "", remind_stop: data.remind_stop || "" }))
      .catch(() => {});
  }
  initial.value = {
    project_code: p.project_code ?? "",
    name: p.name ?? "",
    address: p.address ?? "",
    general_company: p.general_company ?? "",
    employer: p.employer ?? "",
    hour_price: p.hour_price ?? null,
    m2_price: p.m2_price ?? null,
  };
});
</script>
