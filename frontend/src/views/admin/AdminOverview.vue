<template>
  <div v-if="error" class="admin-card"><p class="auth-error">{{ error }}</p></div>
  <div v-else-if="!data" class="skeleton" style="height: 320px" />
  <template v-else>
    <div class="admin-stats">
      <div class="admin-stat admin-stat--hero">
        <span>{{ t("admin.overview.usersTotal") }}</span>
        <strong>{{ data.users_total }}</strong>
        <small>+{{ data.users_new_7d }} {{ t("admin.overview.last7d") }} · +{{ data.users_new_30d }} {{ t("admin.overview.last30d") }}</small>
      </div>
      <div class="admin-stat">
        <span>{{ t("admin.overview.active7d") }}</span>
        <strong>{{ data.users_active_7d }}</strong>
      </div>
      <div class="admin-stat">
        <span>{{ t("admin.overview.reports") }}</span>
        <strong>{{ data.reports_total }}</strong>
        <small>+{{ data.reports_7d }} {{ t("admin.overview.last7d") }}</small>
      </div>
      <div class="admin-stat">
        <span>{{ t("admin.overview.projects") }}</span>
        <strong>{{ data.projects_total }}</strong>
        <small>{{ t("admin.overview.firms", { n: data.firms_total ?? 0, m: data.firm_members ?? 0 }) }}</small>
      </div>
      <div class="admin-stat">
        <span>{{ t("admin.overview.blocked") }}</span>
        <strong>{{ data.users_blocked }}</strong>
      </div>
      <div class="admin-stat">
        <span>{{ t("admin.overview.admins") }}</span>
        <strong>{{ data.admins }}</strong>
      </div>
    </div>

    <div class="admin-grid">
      <!-- Signups per week: one series, so no legend; hover/focus shows the value -->
      <section class="admin-card">
        <h2 class="admin-card__title">{{ t("admin.overview.signups") }}</h2>
        <div class="bars" role="img" :aria-label="chartLabel">
          <div
            v-for="(w, i) in data.signups_by_week"
            :key="w.start"
            class="bars__col"
            tabindex="0"
            :aria-label="`${t('admin.overview.week')} ${w.week}: ${w.count}`"
          >
            <span v-if="i === data.signups_by_week.length - 1 && w.count" class="bars__value">{{ w.count }}</span>
            <span class="bars__bar" :style="{ height: barHeight(w.count) }" />
            <span class="bars__tip" role="tooltip">
              {{ t("admin.overview.week") }} {{ w.week }} · <strong>{{ w.count }}</strong>
            </span>
            <span class="bars__label">{{ w.week }}</span>
          </div>
        </div>
        <table class="visually-hidden">
          <caption>{{ t("admin.overview.signups") }}</caption>
          <tr><th>{{ t("admin.overview.week") }}</th><th>{{ t("admin.overview.count") }}</th></tr>
          <tr v-for="w in data.signups_by_week" :key="w.start"><td>{{ w.week }}/{{ w.year }}</td><td>{{ w.count }}</td></tr>
        </table>
      </section>

      <section class="admin-card">
        <h2 class="admin-card__title">{{ t("admin.overview.roles") }}</h2>
        <ul class="role-split">
          <li v-for="r in roleRows" :key="r.key">
            <RouterLink :to="{ path: '/admin/users', query: { role: r.key } }">
              <span class="role-split__name">{{ r.label }}</span>
              <span class="role-split__track"><span :style="{ width: r.pct + '%' }" /></span>
              <strong>{{ r.count }}</strong>
            </RouterLink>
          </li>
        </ul>
        <p v-if="data.db_size_bytes" class="admin-card__foot">
          {{ t("admin.overview.dbSize") }}: {{ (data.db_size_bytes / 1048576).toFixed(1) }} MB
        </p>
      </section>
    </div>
  </template>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useAdminStore } from "../../stores/admin";
import { ROLES } from "../../constants/roles";

const { t } = useI18n();
const admin = useAdminStore();
const data = ref(null);
const error = ref("");

onMounted(async () => {
  try {
    data.value = await admin.overview();
  } catch {
    error.value = t("admin.loadError");
  }
});

const maxSignups = computed(() =>
  Math.max(1, ...(data.value?.signups_by_week ?? []).map((w) => w.count)),
);
const barHeight = (count) => (count ? `${Math.max(4, (count / maxSignups.value) * 100)}%` : "0");

const chartLabel = computed(() =>
  (data.value?.signups_by_week ?? [])
    .map((w) => `${t("admin.overview.week")} ${w.week}: ${w.count}`)
    .join(", "),
);

const roleRows = computed(() => {
  const roles = data.value?.roles ?? {};
  const total = Math.max(1, data.value?.users_total ?? 1);
  const rows = ROLES.map((r) => ({ key: r.value, label: t(`roles.${r.value}.label`), count: roles[r.value] ?? 0 }));
  if (roles.none) rows.push({ key: "none", label: t("admin.users.noRole"), count: roles.none });
  return rows.map((r) => ({ ...r, pct: Math.round((r.count / total) * 100) }));
});
</script>
