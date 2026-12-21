<template>
  <div class="admin-grid firm-members">
    <section class="admin-card">
      <h2 class="admin-card__title">{{ t("firm.members.linkTitle") }}</h2>
      <p class="admin-card__foot">{{ t("firm.members.linkHint") }}</p>
      <div class="firm-code">
        <code>{{ current.invite_code }}</code>
        <button type="button" class="btn btn--outline btn--sm" @click="copy">
          <CopyIcon :size="15" /> {{ copied ? t("admin.user.copied") : t("admin.user.copy") }}
        </button>
        <button v-if="canShare" type="button" class="btn btn--primary btn--sm" @click="share">
          <Share2Icon :size="15" /> {{ t("firm.members.share") }}
        </button>
      </div>
      <label class="toggle">
        <input type="checkbox" :checked="current.join_open" @change="toggleOpen($event.target.checked)" />
        <span class="toggle__track" aria-hidden="true" />
        <span class="toggle__text">{{ t("firm.members.joinOpen") }}</span>
      </label>
      <button type="button" class="btn btn--outline btn--sm firm-code__rotate" @click="rotate">
        <RefreshCwIcon :size="15" /> {{ t("firm.members.newCode") }}
      </button>
    </section>

    <section class="admin-card">
      <h2 class="admin-card__title">{{ t("firm.members.inviteTitle") }}</h2>
      <p class="admin-card__foot">{{ t("firm.members.inviteHint") }}</p>
      <div class="firm-people">
        <div class="firm-people__tabs" role="tablist">
          <button type="button" role="tab" :aria-selected="mode === 'search'" :class="{ 'is-active': mode === 'search' }" @click="mode = 'search'">
            <SearchIcon :size="14" /> {{ t("firm.members.searchTab") }}
          </button>
          <button type="button" role="tab" :aria-selected="mode === 'email'" :class="{ 'is-active': mode === 'email' }" @click="mode = 'email'">
            <MailIcon :size="14" /> {{ t("firm.members.emailTab") }}
          </button>
        </div>

        <template v-if="mode === 'search'">
          <div class="firm-picker__box">
            <SearchIcon :size="18" class="firm-picker__icon" aria-hidden="true" />
            <input
              v-model="people.query.value"
              type="search"
              autocomplete="off"
              :placeholder="t('firm.members.searchPlaceholder')"
              :aria-label="t('firm.members.searchPlaceholder')"
            />
            <LoaderCircleIcon v-if="people.loading.value" :size="18" class="spin firm-picker__spinner" aria-hidden="true" />
          </div>
          <select v-if="firm.my_role === 'owner' && people.results.value.length" v-model="role" class="firm-people__role" :aria-label="t('firm.members.role')">
            <option value="worker">{{ t("firm.roles.worker") }}</option>
            <option value="manager">{{ t("firm.roles.manager") }}</option>
          </select>
          <ul v-if="people.results.value.length" class="firm-list">
            <li v-for="p in people.results.value" :key="p.id">
              <span class="avatar avatar--round avatar--sm" :class="{ 'avatar--photo': p.avatar_url }">
                <img v-if="p.avatar_url" :src="p.avatar_url" alt="" />
                <template v-else>{{ initials(p.name) }}</template>
              </span>
              <span class="firm-list__main">
                <strong>{{ p.name }}</strong>
                <small>{{ t(`roles.${p.role}.label`) }} · {{ p.email_masked }}</small>
              </span>
              <span v-if="p.invited" class="firm-tag">{{ t("firm.members.invitedChip") }}</span>
              <button v-else type="button" class="btn btn--primary btn--sm" :disabled="busy" @click="invitePerson(p)">
                <UserPlusIcon :size="15" /> {{ t("firm.members.invite") }}
              </button>
            </li>
          </ul>
          <p v-else-if="people.searched.value && !people.loading.value" class="firm-picker__none" role="status">
            {{ people.error.value === "rate" ? t("firm.search.rate") : t("firm.members.noPeople") }}
          </p>
        </template>
      </div>

      <form v-if="mode === 'email'" class="firm-invite" novalidate @submit.prevent="sendInvite">
        <input v-model="email" type="email" :placeholder="t('firm.members.email')" :aria-label="t('firm.members.email')" />
        <select v-if="firm.my_role === 'owner'" v-model="role" :aria-label="t('firm.members.role')">
          <option value="worker">{{ t("firm.roles.worker") }}</option>
          <option value="manager">{{ t("firm.roles.manager") }}</option>
        </select>
        <button type="submit" class="btn btn--primary" :disabled="!email.includes('@') || busy">
          <MailPlusIcon :size="16" /> {{ t("firm.members.invite") }}
        </button>
      </form>
      <p v-if="msg" class="settings__msg" :class="msg.ok ? 'settings__msg--ok' : 'settings__msg--err'" role="status">{{ msg.text }}</p>
      <ul v-if="data?.invites.length" class="firm-list">
        <li v-for="i in data.invites" :key="i.id">
          <span class="firm-list__main">
            <strong>{{ i.name || i.email }}</strong>
            <small v-if="i.name">{{ i.email }}</small>
            <small>{{ t(`firm.roles.${i.role}`) }} · {{ t("firm.members.invited") }} {{ formatDate(i.created_at, locale) }}</small>
          </span>
          <button type="button" class="btn btn--outline btn--sm" @click="cancel(i)">{{ t("confirm.cancel") }}</button>
        </li>
      </ul>
    </section>

    <section v-if="pending.length" class="admin-card firm-members__wide">
      <h2 class="admin-card__title">{{ t("firm.members.requests") }}</h2>
      <ul class="firm-list">
        <li v-for="m in pending" :key="m.user_id">
          <span class="avatar avatar--round avatar--sm" :class="{ 'avatar--photo': m.avatar_url }">
            <img v-if="m.avatar_url" :src="m.avatar_url" alt="" />
            <template v-else>{{ initials(m.name) }}</template>
          </span>
          <span class="firm-list__main">
            <strong>{{ m.name }}</strong>
            <small>{{ m.email }}<template v-if="m.account_role"> · {{ t(`roles.${m.account_role}.label`) }}</template></small>
          </span>
          <span class="firm-list__actions">
            <button type="button" class="btn btn--outline btn--sm" :disabled="busy" @click="remove(m)">{{ t("firm.members.decline") }}</button>
            <button type="button" class="btn btn--primary btn--sm" :disabled="busy" @click="approve(m)">{{ t("firm.members.approve") }}</button>
          </span>
        </li>
      </ul>
    </section>

    <section class="admin-card firm-members__wide">
      <h2 class="admin-card__title">{{ t("firm.members.title") }} ({{ active.length }})</h2>
      <div v-if="!data" class="skeleton" style="height: 120px" />
      <ul v-else class="firm-list">
        <li v-for="m in active" :key="m.user_id">
          <span class="avatar avatar--round avatar--sm" :class="{ 'avatar--photo': m.avatar_url }">
            <img v-if="m.avatar_url" :src="m.avatar_url" alt="" />
            <template v-else>{{ initials(m.name) }}</template>
          </span>
          <span class="firm-list__main">
            <strong>{{ m.name }}</strong>
            <small>{{ m.email }}</small>
          </span>
          <span class="firm-list__actions">
            <select
              v-if="firm.my_role === 'owner' && m.role !== 'owner'"
              :value="m.role"
              :aria-label="t('firm.members.role')"
              @change="setRole(m, $event.target.value)"
            >
              <option value="worker">{{ t("firm.roles.worker") }}</option>
              <option value="manager">{{ t("firm.roles.manager") }}</option>
            </select>
            <span v-else class="flag" :class="{ 'flag--admin': m.role !== 'worker' }">{{ t(`firm.roles.${m.role}`) }}</span>
            <button
              v-if="canRemove(m)"
              type="button"
              class="icon-btn icon-btn--danger"
              :aria-label="t('firm.members.remove')"
              @click="confirmRemove = m"
            >
              <UserMinusIcon :size="16" />
            </button>
          </span>
        </li>
      </ul>
    </section>

    <ConfirmModal
      :model-value="!!confirmRemove"
      :title="t('firm.members.removeTitle', { name: confirmRemove?.name })"
      :message="t('firm.members.removeText')"
      :confirm-label="t('firm.members.remove')"
      variant="danger"
      icon="trash"
      :loading="busy"
      @confirm="remove(confirmRemove)"
      @cancel="confirmRemove = null"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import {
  CopyIcon, LoaderCircleIcon, MailIcon, MailPlusIcon, RefreshCwIcon, SearchIcon, Share2Icon, UserMinusIcon, UserPlusIcon,
} from "lucide-vue-next";
import { useFirmsStore } from "../../stores/firms";
import { useAuthStore } from "../../stores/auth";
import { formatDate, initials } from "../../utils/format";
import ConfirmModal from "../../components/ConfirmModal.vue";
import { useSearch } from "../../utils/useSearch";

const props = defineProps({ firm: { type: Object, required: true } });
const emit = defineEmits(["changed"]);
const { t, locale } = useI18n();
const firms = useFirmsStore();
const auth = useAuthStore();

const data = ref(null);
const current = ref({ ...props.firm });
const email = ref("");
const role = ref("worker");
const busy = ref(false);
const msg = ref(null);
const copied = ref(false);
const confirmRemove = ref(null);
const mode = ref("search"); // invite: "search" by name | "email"
const people = useSearch((q) => firms.people(props.firm.id, q));
const canShare = typeof navigator !== "undefined" && !!navigator.share;

const link = computed(() => `${window.location.origin}/join/${current.value.invite_code}`);
const pending = computed(() => data.value?.members.filter((m) => m.status === "pending") ?? []);
const active = computed(() => data.value?.members.filter((m) => m.status === "active") ?? []);

const canRemove = (m) =>
  m.role !== "owner" && m.user_id !== auth.user?.id && (m.role === "worker" || props.firm.my_role === "owner");

async function load() {
  data.value = await firms.members(props.firm.id);
}

async function copy() {
  await navigator.clipboard?.writeText(link.value);
  copied.value = true;
  setTimeout(() => (copied.value = false), 2000);
}

function share() {
  navigator.share({ title: props.firm.name, text: t("firm.members.shareText", { firm: props.firm.name }), url: link.value }).catch(() => {});
}

async function rotate() {
  current.value = await firms.rotateCode(props.firm.id);
}

async function toggleOpen(open) {
  current.value = await firms.setJoinOpen(props.firm.id, open);
}

async function run(fn) {
  busy.value = true;
  msg.value = null;
  try {
    await fn();
    await load();
    emit("changed");
  } catch (e) {
    msg.value = { ok: false, text: e?.response?.data?.detail || t("admin.actionError") };
  } finally {
    busy.value = false;
  }
}

function sendInvite() {
  return run(async () => {
    const res = await firms.invite(props.firm.id, email.value.trim(), role.value);
    msg.value = { ok: true, text: res.has_account ? t("firm.members.invitedExisting") : t("firm.members.invitedNew") };
    email.value = "";
  });
}

function invitePerson(p) {
  return run(async () => {
    await firms.inviteUser(props.firm.id, p.id, role.value);
    msg.value = { ok: true, text: t("firm.members.invitedPerson", { name: p.name }) };
    await people.refresh();
  });
}

const cancel = (i) => run(() => firms.cancelInvite(props.firm.id, i.id));
const approve = (m) => run(() => firms.approve(props.firm.id, m.user_id));
const setRole = (m, r) => run(() => firms.setRole(props.firm.id, m.user_id, r));
const remove = (m) =>
  run(async () => {
    await firms.removeMember(props.firm.id, m.user_id);
    confirmRemove.value = null;
  });

onMounted(load);
</script>
