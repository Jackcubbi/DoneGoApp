<template>
  <div class="admin-grid">
    <form class="admin-card firm-form" novalidate @submit.prevent="save">
      <h2 class="admin-card__title">{{ t("firm.settings.details") }}</h2>
      <div class="field">
        <label for="fs-name">{{ t("firm.create.name") }} <span class="req">*</span></label>
        <input id="fs-name" v-model="form.name" type="text" maxlength="120" />
      </div>
      <div class="field">
        <label for="fs-bid">{{ t("settings.fields.business_id") }}</label>
        <input id="fs-bid" v-model="form.business_id" type="text" placeholder="1234567-8" />
      </div>
      <p class="settings__hint">{{ t("firm.settings.bidHint") }}</p>
      <div class="settings__save">
        <p v-if="msg" class="settings__msg" :class="msg.ok ? 'settings__msg--ok' : 'settings__msg--err'" role="status">{{ msg.text }}</p>
        <button type="submit" class="btn btn--primary" :disabled="!form.name.trim() || busy">{{ t("settings.save") }}</button>
      </div>
    </form>

    <section class="admin-card">
      <h2 class="admin-card__title">{{ t("timer.firm.title") }}</h2>
      <label class="toggle">
        <input :checked="timerOn" type="checkbox" :disabled="timerBusy" data-firm-timer @change="setTimer($event.target.checked)" />
        <span class="toggle__track" aria-hidden="true" />
        <span class="toggle__text">
          <strong>{{ t("timer.firm.toggle") }}</strong>
          <small>{{ t("timer.firm.hint") }}</small>
        </span>
      </label>
    </section>

    <section v-if="firm.my_role === 'owner'" class="admin-card">
      <h2 class="admin-card__title">{{ t("firm.settings.transfer") }}</h2>
      <p class="admin-card__foot">{{ t("firm.settings.transferHint") }}</p>
      <div class="firm-invite">
        <select v-model="newOwner" :aria-label="t('firm.settings.transfer')">
          <option value="">{{ t("firm.settings.pickManager") }}</option>
          <option v-for="m in managers" :key="m.user_id" :value="m.user_id">{{ m.name }}</option>
        </select>
        <button type="button" class="btn btn--outline" :disabled="!newOwner || busy" @click="confirm = 'transfer'">
          {{ t("firm.settings.transferButton") }}
        </button>
      </div>
      <p v-if="!managers.length" class="settings__hint">{{ t("firm.settings.noManagers") }}</p>

      <div class="danger-action firm-danger">
        <button type="button" @click="confirm = 'delete'">
          <Trash2Icon :size="16" /> {{ t("firm.settings.delete") }}
        </button>
      </div>
    </section>

    <ConfirmModal
      :model-value="confirm === 'transfer'"
      :title="t('firm.settings.transferTitle')"
      :message="t('firm.settings.transferText')"
      :confirm-label="t('firm.settings.transferButton')"
      variant="warning"
      :loading="busy"
      @confirm="transfer"
      @cancel="confirm = null"
    />
    <ConfirmModal
      :model-value="confirm === 'delete'"
      :title="t('firm.settings.deleteTitle', { firm: firm.name })"
      :message="t('firm.settings.deleteText')"
      :confirm-label="t('firm.settings.delete')"
      variant="danger"
      icon="trash"
      :loading="busy"
      @confirm="remove"
      @cancel="confirm = null"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { FIRM_ROLES } from "../../constants/roles";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import { Trash2Icon } from "lucide-vue-next";
import { useFirmsStore } from "../../stores/firms";
import { useAuthStore } from "../../stores/auth";
import ConfirmModal from "../../components/ConfirmModal.vue";

const props = defineProps({ firm: { type: Object, required: true } });
const emit = defineEmits(["changed"]);
const { t } = useI18n();
const router = useRouter();
const firms = useFirmsStore();
const auth = useAuthStore();

const form = reactive({ name: props.firm.name, business_id: props.firm.business_id ?? "" });
const members = ref([]);
const newOwner = ref("");
const confirm = ref(null);
const busy = ref(false);
// The timer (Ajastin) of the firm's projects
const timerOn = ref(props.firm.timer_enabled !== false);
const timerBusy = ref(false);
async function setTimer(on) {
  timerBusy.value = true;
  try {
    const { data } = await firms.setTimer(props.firm.id, on);
    timerOn.value = data.timer_enabled;
    emit("changed", data);
  } catch {
    timerOn.value = !on;
  } finally {
    timerBusy.value = false;
  }
}
const msg = ref(null);
// Ownership can go to a member whose account role can own a firm (Yritys/Toiminimi)
const managers = computed(() =>
  members.value.filter(
    (m) => m.status === "active" && m.role !== "owner" && FIRM_ROLES.includes(m.account_role) && m.user_id !== auth.user?.id,
  ),
);

function errorText(e) {
  const d = e?.response?.data?.detail;
  if (e?.response?.status === 422) return t("settings.invalidBusinessId");
  if (d === "Business ID already registered") return t("firm.create.bidTaken");
  if (d === "That person already owns a firm") return t("firm.settings.ownsFirm");
  return d || t("settings.error");
}

async function save() {
  busy.value = true;
  msg.value = null;
  try {
    await firms.update(props.firm.id, { name: form.name.trim(), business_id: form.business_id.trim() || null });
    msg.value = { ok: true, text: t("settings.saved") };
    emit("changed");
  } catch (e) {
    msg.value = { ok: false, text: errorText(e) };
  } finally {
    busy.value = false;
  }
}

async function transfer() {
  busy.value = true;
  try {
    await firms.transfer(props.firm.id, Number(newOwner.value));
    confirm.value = null;
    emit("changed");
  } catch (e) {
    confirm.value = null;
    msg.value = { ok: false, text: errorText(e) };
  } finally {
    busy.value = false;
  }
}

async function remove() {
  busy.value = true;
  try {
    await firms.remove(props.firm.id);
    router.replace("/settings#firms");
  } finally {
    busy.value = false;
  }
}

onMounted(async () => {
  if (props.firm.my_role === "owner") members.value = (await firms.members(props.firm.id)).members;
});
</script>
