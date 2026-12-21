<template>
  <div>
    <RouterLink to="/admin/users" class="back-link-sm">
      <ArrowLeftIcon :size="15" /> {{ t("admin.tabs.users") }}
    </RouterLink>

    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="!user" class="skeleton" style="height: 320px" />
    <template v-else>
      <section class="admin-card admin-profile">
        <span class="avatar avatar--round admin-profile__avatar" :class="{ 'avatar--photo': user.avatar_url }">
          <img v-if="user.avatar_url" :src="user.avatar_url" alt="" />
          <template v-else>{{ initials(`${user.name} ${user.surname}`) }}</template>
        </span>
        <div class="admin-profile__body">
          <h2>{{ user.name }} {{ user.surname }}</h2>
          <a :href="`mailto:${user.email}`">{{ user.email }}</a>
          <span v-if="user.phone">{{ user.phone }}</span>
          <span class="flags">
            <span v-if="user.role" class="flag">{{ t(`roles.${user.role}.label`) }}</span>
            <span v-if="user.is_admin" class="flag flag--admin">
              {{ user.is_protected_admin ? t("admin.user.ownerAdmin") : t("admin.users.flagAdmin") }}
            </span>
            <span v-if="user.is_blocked" class="flag flag--blocked">{{ t("admin.users.flagBlocked") }}</span>
          </span>
        </div>
      </section>

      <div class="admin-grid">
        <section class="admin-card">
          <h2 class="admin-card__title">{{ t("admin.user.account") }}</h2>
          <dl class="admin-dl">
            <dt>{{ t("admin.users.created") }}</dt><dd>{{ formatDateTime(user.created_at, locale) }}</dd>
            <dt>{{ t("admin.users.lastLogin") }}</dt>
            <dd>{{ user.last_login_at ? formatDateTime(user.last_login_at, locale) : t("admin.users.never") }}</dd>
            <dt>{{ t("admin.users.projects") }}</dt><dd>{{ user.project_count }}</dd>
            <dt>{{ t("admin.users.reports") }}</dt><dd>{{ user.report_count }}</dd>
            <template v-for="f in BUSINESS" :key="f">
              <template v-if="user[f]">
                <dt>{{ t(`settings.fields.${f}`) }}</dt><dd>{{ user[f] }}</dd>
              </template>
            </template>
          </dl>
          <p class="admin-card__foot">{{ t("admin.user.privacyNote") }}</p>
        </section>

        <section class="admin-card">
          <h2 class="admin-card__title">{{ t("admin.user.actions") }}</h2>
          <div class="admin-actions">
            <button type="button" class="btn btn--outline" :disabled="busy" @click="makeResetLink">
              <KeyRoundIcon :size="16" /> {{ t("admin.user.resetLink") }}
            </button>
            <div v-if="reset" class="admin-reset">
              <input :value="reset.url" readonly :aria-label="t('admin.user.resetLink')" @focus="$event.target.select()" />
              <button type="button" class="btn btn--primary btn--sm" @click="copy">
                <CopyIcon :size="14" /> {{ copied ? t("admin.user.copied") : t("admin.user.copy") }}
              </button>
              <small>{{ t("admin.user.resetHint", { time: formatDateTime(reset.expires_at, locale) }) }}</small>
            </div>
            <button type="button" class="btn btn--outline" :disabled="busy" @click="exportData">
              <DownloadIcon :size="16" /> {{ t("admin.user.export") }}
            </button>
            <template v-if="!isSelf && !user.is_protected_admin">
              <button type="button" class="btn btn--outline" :disabled="busy" @click="ask('admin')">
                <ShieldIcon :size="16" />
                {{ user.is_admin ? t("admin.user.revokeAdmin") : t("admin.user.grantAdmin") }}
              </button>
              <button type="button" class="btn btn--outline" :disabled="busy" @click="ask('block')">
                <BanIcon :size="16" />
                {{ user.is_blocked ? t("admin.user.unblock") : t("admin.user.block") }}
              </button>
              <button type="button" class="btn btn--danger" :disabled="busy" @click="ask('delete')">
                <Trash2Icon :size="16" /> {{ t("admin.user.delete") }}
              </button>
            </template>
            <p v-else class="admin-card__foot">
              {{ isSelf ? t("admin.user.selfNote") : t("admin.user.ownerNote") }}
            </p>
          </div>
          <p v-if="actionError" class="auth-error" role="alert">{{ actionError }}</p>
        </section>
      </div>

      <section class="admin-card">
        <h2 class="admin-card__title">{{ t("admin.user.history") }}</h2>
        <AuditList :items="user.audit" />
      </section>
    </template>

    <ConfirmModal
      v-model="confirm.open"
      :title="confirm.title"
      :message="confirm.message"
      :confirm-label="confirm.label"
      :cancel-label="t('confirm.cancel')"
      :variant="confirm.variant"
      :icon="confirm.icon"
      :loading="busy"
      @confirm="runConfirmed"
      @cancel="confirm.open = false"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import {
  ArrowLeftIcon,
  BanIcon,
  CopyIcon,
  DownloadIcon,
  KeyRoundIcon,
  ShieldIcon,
  Trash2Icon,
} from "lucide-vue-next";
import { useAdminStore } from "../../stores/admin";
import { useAuthStore } from "../../stores/auth";
import ConfirmModal from "../../components/ConfirmModal.vue";
import AuditList from "../../components/AuditList.vue";
import { formatDateTime, initials } from "../../utils/format";

const BUSINESS = ["company_name", "business_id", "vat_id", "address", "iban", "employer", "invoicing_service"];

const { t, locale } = useI18n();
const admin = useAdminStore();
const auth = useAuthStore();
const route = useRoute();
const router = useRouter();

const user = ref(null);
const error = ref("");
const actionError = ref("");
const busy = ref(false);
const reset = ref(null);
const copied = ref(false);
const confirm = reactive({ open: false, kind: "", title: "", message: "", label: "", variant: "danger", icon: "alert" });

const id = computed(() => Number(route.params.id));
const isSelf = computed(() => auth.user?.id === id.value);

async function load() {
  try {
    user.value = await admin.user(id.value);
  } catch (e) {
    error.value = e?.response?.status === 404 ? t("admin.user.notFound") : t("admin.loadError");
  }
}

function ask(kind) {
  const u = user.value;
  const name = `${u.name} ${u.surname}`;
  const opts = {
    block: u.is_blocked
      ? { title: t("admin.user.unblockTitle", { name }), message: t("admin.user.unblockText"), label: t("admin.user.unblock"), variant: "info", icon: "check" }
      : { title: t("admin.user.blockTitle", { name }), message: t("admin.user.blockText"), label: t("admin.user.block"), variant: "warning", icon: "alert" },
    admin: u.is_admin
      ? { title: t("admin.user.revokeTitle", { name }), message: t("admin.user.revokeText"), label: t("admin.user.revokeAdmin"), variant: "warning", icon: "alert" }
      : { title: t("admin.user.grantTitle", { name }), message: t("admin.user.grantText"), label: t("admin.user.grantAdmin"), variant: "warning", icon: "alert" },
    delete: { title: t("admin.user.deleteTitle", { name }), message: t("admin.user.deleteText"), label: t("admin.user.delete"), variant: "danger", icon: "trash" },
  }[kind];
  Object.assign(confirm, opts, { open: true, kind });
}

async function runConfirmed() {
  busy.value = true;
  actionError.value = "";
  try {
    const u = user.value;
    if (confirm.kind === "block") await admin.block(u.id, !u.is_blocked);
    if (confirm.kind === "admin") await admin.setAdmin(u.id, !u.is_admin);
    if (confirm.kind === "delete") {
      await admin.remove(u.id);
      confirm.open = false;
      router.replace("/admin/users");
      return;
    }
    confirm.open = false;
    await load();
  } catch {
    actionError.value = t("admin.actionError");
    confirm.open = false;
  } finally {
    busy.value = false;
  }
}

async function makeResetLink() {
  busy.value = true;
  actionError.value = "";
  copied.value = false;
  try {
    reset.value = await admin.resetLink(id.value);
    await load();
  } catch {
    actionError.value = t("admin.actionError");
  } finally {
    busy.value = false;
  }
}

async function copy() {
  try {
    await navigator.clipboard.writeText(reset.value.url);
    copied.value = true;
  } catch {
    copied.value = false;
  }
}

async function exportData() {
  busy.value = true;
  try {
    await admin.exportUser(id.value);
    await load();
  } catch {
    actionError.value = t("admin.actionError");
  } finally {
    busy.value = false;
  }
}

onMounted(load);
</script>
