<template>
  <div>
    <form class="admin-filters" role="search" @submit.prevent="search">
      <input
        v-model="q"
        type="search"
        class="admin-filters__q"
        :placeholder="t('admin.users.search')"
        :aria-label="t('admin.users.search')"
      />
      <select v-model="role" :aria-label="t('register.role')" @change="search">
        <option value="">{{ t("admin.users.allRoles") }}</option>
        <option v-for="r in ROLES" :key="r.value" :value="r.value">{{ t(`roles.${r.value}.label`) }}</option>
        <option value="none">{{ t("admin.users.noRole") }}</option>
      </select>
      <select v-model="status" :aria-label="t('admin.users.status')" @change="search">
        <option value="">{{ t("admin.users.allStatuses") }}</option>
        <option v-for="s in STATUSES" :key="s" :value="s">{{ t(`admin.users.statuses.${s}`) }}</option>
      </select>
      <select v-model="sort" :aria-label="t('admin.users.sort')" @change="search">
        <option v-for="s in SORTS" :key="s" :value="s">{{ t(`admin.users.sorts.${s}`) }}</option>
      </select>
    </form>

    <p class="admin-count">{{ t("admin.users.count", { n: result.total }) }}</p>

    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="loading && !result.items.length" class="skeleton" style="height: 260px" />
    <div v-else-if="!result.items.length" class="empty"><p>{{ t("admin.users.none") }}</p></div>
    <template v-else>
      <!-- Desktop table -->
      <table class="dtable only-desktop admin-table">
        <thead>
          <tr>
            <th>{{ t("admin.users.name") }}</th>
            <th>{{ t("register.role") }}</th>
            <th>{{ t("admin.users.created") }}</th>
            <th>{{ t("admin.users.lastLogin") }}</th>
            <th class="num">{{ t("admin.users.projects") }}</th>
            <th class="num">{{ t("admin.users.reports") }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="u in result.items" :key="u.id" @click="open(u)">
            <td>
              <RouterLink :to="`/admin/users/${u.id}`" class="admin-user" @click.stop>
                <strong>{{ u.name }} {{ u.surname }}</strong>
                <span>{{ u.email }}</span>
              </RouterLink>
              <UserFlags :user="u" />
            </td>
            <td>{{ u.role ? t(`roles.${u.role}.label`) : "—" }}</td>
            <td>{{ formatDate(u.created_at, locale) }}</td>
            <td>{{ u.last_login_at ? formatDateTime(u.last_login_at, locale) : t("admin.users.never") }}</td>
            <td class="num">{{ u.project_count }}</td>
            <td class="num">{{ u.report_count }}</td>
          </tr>
        </tbody>
      </table>

      <!-- Mobile cards -->
      <div class="list-card only-mobile">
        <RouterLink v-for="u in result.items" :key="u.id" :to="`/admin/users/${u.id}`" class="row">
          <span class="row__body">
            <span class="row__title">{{ u.name }} {{ u.surname }}</span>
            <span class="row__sub">{{ u.email }}</span>
            <span class="row__sub">
              {{ u.role ? t(`roles.${u.role}.label`) : "—" }} · {{ u.report_count }} {{ t("admin.users.reportsShort") }}
            </span>
            <UserFlags :user="u" />
          </span>
          <ChevronRightIcon :size="18" />
        </RouterLink>
      </div>

      <div v-if="pages > 1" class="admin-pager">
        <button type="button" class="btn btn--outline btn--sm" :disabled="page <= 1" @click="go(page - 1)">
          <ChevronLeftIcon :size="16" />
        </button>
        <span>{{ page }} / {{ pages }}</span>
        <button type="button" class="btn btn--outline btn--sm" :disabled="page >= pages" @click="go(page + 1)">
          <ChevronRightIcon :size="16" />
        </button>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, h, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { ChevronLeftIcon, ChevronRightIcon } from "lucide-vue-next";
import { useAdminStore } from "../../stores/admin";
import { ROLES } from "../../constants/roles";
import { formatDate, formatDateTime } from "../../utils/format";

const STATUSES = ["active", "blocked", "admin", "never"];
const SORTS = ["created", "last_login", "name"];

const { t, locale } = useI18n();
const admin = useAdminStore();
const route = useRoute();
const router = useRouter();

// Filters live in the URL so back/forward and links from the overview work
const q = ref(route.query.q ?? "");
const role = ref(route.query.role ?? "");
const status = ref(route.query.status ?? "");
const sort = ref(route.query.sort ?? "created");
const page = ref(Number(route.query.page) || 1);
const result = ref({ total: 0, items: [], page_size: 25 });
const loading = ref(false);
const error = ref("");

const pages = computed(() => Math.max(1, Math.ceil(result.value.total / result.value.page_size)));

const UserFlags = (props) => {
  const u = props.user;
  const flags = [];
  if (u.is_admin) flags.push(h("span", { class: "flag flag--admin" }, t("admin.users.flagAdmin")));
  if (u.is_blocked) flags.push(h("span", { class: "flag flag--blocked" }, t("admin.users.flagBlocked")));
  return flags.length ? h("span", { class: "flags" }, flags) : null;
};
UserFlags.props = ["user"];

async function load() {
  loading.value = true;
  error.value = "";
  try {
    result.value = await admin.users({
      q: q.value, role: role.value, status: status.value, sort: sort.value, page: page.value,
    });
  } catch {
    error.value = t("admin.loadError");
  } finally {
    loading.value = false;
  }
}

function pushQuery() {
  const query = { q: q.value || undefined, role: role.value || undefined, status: status.value || undefined,
    sort: sort.value !== "created" ? sort.value : undefined, page: page.value > 1 ? page.value : undefined };
  router.replace({ query });
}

function search() {
  page.value = 1;
  pushQuery();
}

function go(p) {
  page.value = p;
  pushQuery();
}

function open(u) {
  router.push(`/admin/users/${u.id}`);
}

watch(() => route.query, (query) => {
  if (route.path !== "/admin/users") return; // leaving the page
  q.value = query.q ?? "";
  role.value = query.role ?? "";
  status.value = query.status ?? "";
  sort.value = query.sort ?? "created";
  page.value = Number(query.page) || 1;
  load();
});

onMounted(load);
</script>
