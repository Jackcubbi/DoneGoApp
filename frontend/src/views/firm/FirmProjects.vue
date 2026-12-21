<template>
  <div>
    <div class="admin-filters">
      <RouterLink :to="`/firm/${firm.id}/projects/new`" class="btn btn--primary">
        <PlusIcon :size="16" /> {{ t("firm.projects.new") }}
      </RouterLink>
    </div>
    <p class="admin-count">{{ t("firm.projects.hint") }}</p>

    <div v-if="!projects" class="skeleton" style="height: 200px" />
    <div v-else-if="!projects.length" class="empty"><p>{{ t("firm.projects.empty") }}</p></div>
    <div v-else class="firm-projects">
      <section v-for="p in projects" :key="p.id" class="admin-card firm-project">
        <div class="firm-project__head">
          <div>
            <h2 class="admin-card__title">
              <RouterLink :to="`/projects/${p.id}`">{{ p.name }}</RouterLink>
            </h2>
            <p class="admin-card__foot">
              <template v-if="p.project_code">#{{ p.project_code }} · </template>
              <template v-if="p.address">{{ p.address }} · </template>
              <template v-if="p.parent_project_id">{{ t("firm.projects.subcontract", { main: p.general_company }) }} · </template>
              {{ t("firm.projects.workers", { n: p.member_ids.length }) }}
            </p>
          </div>
          <div class="firm-project__actions">
            <RouterLink v-if="p.waiting" :to="`/firm/${firm.id}/reports?status=submitted&project=${p.id}`" class="rchip rchip--submitted">
              {{ t("firm.projects.waiting", { n: p.waiting }) }}
            </RouterLink>
            <RouterLink :to="`/projects/${p.id}/edit`" class="icon-btn" :aria-label="t('project.edit')">
              <PencilIcon :size="15" />
            </RouterLink>
            <button
              type="button"
              class="btn btn--outline btn--sm"
              :aria-expanded="open === p.id"
              @click="toggle(p)"
            >
              <UsersIcon :size="15" /> {{ t("firm.projects.assign") }}
            </button>
          </div>
        </div>

        <div v-if="open === p.id" class="firm-assign">
          <p v-if="!workers.length" class="admin-card__foot">{{ t("firm.projects.noWorkers") }}</p>
          <label v-for="m in workers" :key="m.user_id" class="firm-assign__item">
            <input v-model="picked" type="checkbox" :value="m.user_id" />
            <span>{{ m.name }} <small>{{ t(`firm.roles.${m.role}`) }}</small></span>
          </label>
          <div class="firm-assign__save">
            <button type="button" class="btn btn--primary btn--sm" :disabled="busy" @click="save(p)">{{ t("settings.save") }}</button>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { PencilIcon, PlusIcon, UsersIcon } from "lucide-vue-next";
import { useFirmsStore } from "../../stores/firms";

const props = defineProps({ firm: { type: Object, required: true } });
const { t } = useI18n();
const firms = useFirmsStore();

const projects = ref(null);
const workers = ref([]);
const open = ref(null);
const picked = ref([]);
const busy = ref(false);

async function toggle(p) {
  if (open.value === p.id) {
    open.value = null;
    return;
  }
  if (!workers.value.length) {
    const data = await firms.members(props.firm.id);
    workers.value = data.members.filter((m) => m.status === "active");
  }
  picked.value = [...p.member_ids];
  open.value = p.id;
}

async function save(p) {
  busy.value = true;
  try {
    const { member_ids } = await firms.assign(props.firm.id, p.id, picked.value);
    p.member_ids = member_ids;
    open.value = null;
  } finally {
    busy.value = false;
  }
}

onMounted(async () => {
  projects.value = await firms.projects(props.firm.id);
});
</script>
