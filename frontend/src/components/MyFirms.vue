<template>
  <section id="firms" class="settings__section">
    <div class="fieldset">
      <h2 class="fieldset__legend">{{ t("firm.mine.title") }}</h2>
      <p class="settings__hint">{{ t("firm.mine.hint") }}</p>

      <div v-if="!firms.mine" class="skeleton" style="height: 80px" />
      <template v-else>
        <ul v-if="firms.invites.length" class="firm-list firm-list--invites">
          <li v-for="i in firms.invites" :key="i.id">
            <MailIcon :size="20" class="firm-list__icon" />
            <span class="firm-list__main">
              <strong>{{ i.org.name }}</strong>
              <small>{{ t("firm.mine.invitedAs", { role: t(`firm.roles.${i.role}`) }) }}</small>
            </span>
            <span class="firm-list__actions">
              <button type="button" class="btn btn--outline btn--sm" :disabled="busy" @click="run(() => firms.declineInvite(i.id))">
                {{ t("firm.members.decline") }}
              </button>
              <button type="button" class="btn btn--primary btn--sm" :disabled="busy" @click="run(() => firms.acceptInvite(i.id))">
                {{ t("firm.mine.accept") }}
              </button>
            </span>
          </li>
        </ul>

        <ul v-if="memberships.length" class="firm-list">
          <li v-for="f in memberships" :key="f.id">
            <BriefcaseIcon :size="20" class="firm-list__icon" />
            <span class="firm-list__main">
              <strong>{{ f.name }}</strong>
              <small>
                {{ f.my_status === "pending" ? t("firm.mine.pending") : t(`firm.roles.${f.my_role}`) }}
                <template v-if="f.my_status === 'active'"> · {{ t("firm.memberCount", { n: f.member_count }) }}</template>
              </small>
              <small v-if="f.paused" class="firm-paused">
                <CirclePauseIcon :size="14" />
                {{ f.my_role === "owner" ? t("firm.mine.pausedOwner") : t("firm.mine.pausedMember") }}
              </small>
            </span>
            <span class="firm-list__actions">
              <RouterLink v-if="isManager(f)" :to="`/firm/${f.id}`" class="btn btn--primary btn--sm">
                {{ t("firm.mine.open") }}
              </RouterLink>
              <button v-if="f.my_role !== 'owner'" type="button" class="btn btn--outline btn--sm" @click="leaving = f">
                {{ f.my_status === "pending" ? t("confirm.cancel") : t("firm.mine.leave") }}
              </button>
            </span>
          </li>
        </ul>
        <p v-else-if="!firms.invites.length && !ownsFirm" class="settings__hint">{{ t("firm.mine.none") }}</p>

        <div class="firm-find">
          <div class="field">
            <label for="mf-find">{{ t("firm.search.title") }}</label>
            <FirmPicker v-model="picked" input-id="mf-find" />
          </div>
          <button v-if="picked" type="button" class="btn btn--primary" :disabled="busy" @click="confirmJoin = true">
            <SendIcon :size="16" /> {{ t("firm.search.request") }}
          </button>
        </div>
        <p v-if="sent" class="settings__msg settings__msg--ok" role="status">{{ sent }}</p>

        <form class="firm-invite" novalidate @submit.prevent="joinWithCode">
          <input
            v-model="code"
            type="text"
            autocapitalize="characters"
            maxlength="10"
            :placeholder="t('firm.mine.codePlaceholder')"
            :aria-label="t('firm.mine.code')"
          />
          <button type="submit" class="btn btn--outline" :disabled="code.trim().length < 10">{{ t("firm.mine.join") }}</button>
        </form>

        <label v-if="isJoiner" class="toggle firm-discover">
          <input type="checkbox" :checked="auth.user?.discoverable !== false" :disabled="busy" @change="setDiscoverable($event)" />
          <span class="toggle__track" aria-hidden="true" />
          <span class="toggle__text">
            {{ t("firm.mine.discoverable") }}
            <small>{{ t("firm.mine.discoverableHint") }}</small>
          </span>
        </label>

        <div v-if="firms.mine.can_create" class="firm-create">
          <button v-if="!creating" type="button" class="btn btn--primary" @click="startCreate">
            <PlusIcon :size="16" /> {{ t("firm.create.button") }}
          </button>
          <form v-else class="fields fields--2" novalidate @submit.prevent="create">
            <div class="field">
              <label for="fc-name">{{ t("firm.create.name") }} <span class="req">*</span></label>
              <input id="fc-name" v-model="form.name" type="text" maxlength="120" />
            </div>
            <div class="field">
              <label for="fc-bid">{{ t("settings.fields.business_id") }}</label>
              <input id="fc-bid" v-model="form.business_id" type="text" placeholder="1234567-8" />
            </div>
            <p class="settings__hint settings__wide">{{ t("firm.create.hint") }}</p>
            <div class="settings__save settings__wide">
              <button type="button" class="btn btn--outline" @click="creating = false">{{ t("confirm.cancel") }}</button>
              <button type="submit" class="btn btn--primary" :disabled="!form.name.trim() || busy">{{ t("firm.create.submit") }}</button>
            </div>
          </form>
        </div>
        <p v-if="error" class="settings__msg settings__msg--err" role="alert">{{ error }}</p>
      </template>
    </div>

    <ConfirmModal
      :model-value="!!leaving"
      :title="t('firm.mine.leaveTitle', { firm: leaving?.name })"
      :message="t('firm.mine.leaveText')"
      :confirm-label="t('firm.mine.leave')"
      variant="danger"
      icon="logout"
      :loading="busy"
      @confirm="leave"
      @cancel="leaving = null"
    />

    <!-- A join request is sent only after the user confirms it -->
    <ConfirmModal
      :model-value="confirmJoin && !!picked"
      :title="t('firm.join.confirmTitle', { firm: picked?.name })"
      :message="t('firm.join.confirmText', { firm: picked?.name })"
      :confirm-label="t('firm.search.request')"
      :cancel-label="t('confirm.cancel')"
      variant="info"
      icon="send"
      :loading="busy"
      @confirm="sendRequest"
      @cancel="confirmJoin = false"
    />
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import { BriefcaseIcon, CirclePauseIcon, MailIcon, PlusIcon, SendIcon } from "lucide-vue-next";
import { MANAGE, useFirmsStore } from "../stores/firms";
import { useAuthStore } from "../stores/auth";
import { useProjectsStore } from "../stores/projects";
import ConfirmModal from "./ConfirmModal.vue";
import FirmPicker from "./FirmPicker.vue";
import { JOINER_ROLES } from "../constants/roles";

const { t } = useI18n();
const router = useRouter();
const firms = useFirmsStore();
const auth = useAuthStore();

const busy = ref(false);
const error = ref("");
const code = ref("");
const creating = ref(false);
const leaving = ref(null);
const form = reactive({ name: "", business_id: "" });

// Your own firm is opened from the sidebar (Yritys); it is listed here only while paused
const memberships = computed(() => firms.firms.filter((f) => f.my_role !== "owner" || f.paused));
const ownsFirm = computed(() => firms.firms.some((f) => f.my_role === "owner"));
const picked = ref(null);
const confirmJoin = ref(false);
const sent = ref("");
const isJoiner = computed(() => JOINER_ROLES.includes(auth.user?.role));

function joinError(e) {
  const s = e?.response?.status;
  if (s === 403) return t("firm.join.closed");
  if (s === 404) return t("firm.join.invalid");
  if (s === 429) return t("support.tooMany");
  return e?.response?.data?.detail || t("admin.actionError");
}

async function sendRequest() {
  busy.value = true;
  error.value = "";
  sent.value = "";
  try {
    const res = await firms.requestJoin(picked.value.id);
    sent.value = res.status === "active" ? t("firm.join.already") : t("firm.search.sent", { firm: picked.value.name });
    picked.value = null;
  } catch (e) {
    error.value = joinError(e);
  } finally {
    busy.value = false;
    confirmJoin.value = false;
  }
}

async function setDiscoverable(event) {
  const on = event.target.checked;
  busy.value = true;
  error.value = "";
  try {
    await auth.updateMe({ discoverable: on });
  } catch {
    event.target.checked = !on;
    error.value = t("settings.error");
  } finally {
    busy.value = false;
  }
}

const isManager = (f) => f.my_status === "active" && MANAGE.includes(f.my_role) && !f.paused;

async function run(fn) {
  busy.value = true;
  error.value = "";
  try {
    await fn();
    useProjectsStore().fetchProjects();
  } catch (e) {
    error.value = e?.response?.data?.detail || t("admin.actionError");
  } finally {
    busy.value = false;
  }
}

function joinWithCode() {
  router.push(`/join/${code.value.trim().toUpperCase()}`);
}

function startCreate() {
  form.name = auth.user?.company_name || "";
  form.business_id = auth.user?.business_id || "";
  creating.value = true;
}

async function create() {
  busy.value = true;
  error.value = "";
  try {
    const firm = await firms.create({ name: form.name.trim(), business_id: form.business_id.trim() || null });
    router.push(`/firm/${firm.id}`);
  } catch (e) {
    const d = e?.response?.data?.detail;
    error.value =
      e?.response?.status === 422
        ? t("settings.invalidBusinessId")
        : d === "Business ID already registered"
          ? t("firm.create.bidTaken")
          : d || t("settings.error");
  } finally {
    busy.value = false;
  }
}

async function leave() {
  const f = leaving.value;
  await run(() => firms.leave(f.id));
  leaving.value = null;
}

onMounted(() => firms.loadMine());
</script>
