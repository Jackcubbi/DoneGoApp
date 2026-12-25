<template>
  <div class="settings">
    <!-- Mobile top bar -->
    <div class="topbar only-mobile">
      <RouterLink to="/dashboard" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ t("nav.dashboard") }}
      </RouterLink>
      <span class="eyebrow">{{ t("settings.eyebrow") }}</span>
    </div>

    <div class="page-head">
      <div>
        <span class="eyebrow only-desktop">{{ t("settings.eyebrow") }}</span>
        <h1>{{ t("settings.title") }}</h1>
        <p class="page-head__sub">{{ t("settings.subtitle") }}</p>
      </div>
    </div>

    <template v-if="auth.user">
      <!-- 1. Profile -->
      <form class="settings__section" novalidate @submit.prevent="saveProfile">
        <div class="fieldset">
          <h2 class="fieldset__legend">{{ t("settings.profileTitle") }}</h2>
          <div class="settings__photo">
            <UserAvatar class="settings__avatar" />
            <div class="settings__photo-body">
              <div class="settings__photo-actions">
                <label class="btn btn--outline btn--sm" :class="{ 'is-busy': busy.photo }">
                  <LoaderCircleIcon v-if="busy.photo" :size="16" class="spin" />
                  <CameraIcon v-else :size="16" />
                  {{ auth.user.avatar_url ? t("settings.photoChange") : t("settings.photoAdd") }}
                  <input
                    ref="photoInput"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    class="visually-hidden"
                    :disabled="busy.photo"
                    @change="uploadPhoto"
                  />
                </label>
                <button
                  v-if="auth.user.avatar_url"
                  type="button"
                  class="btn btn--outline btn--sm"
                  :disabled="busy.photo"
                  @click="removePhoto"
                >
                  <Trash2Icon :size="16" /> {{ t("settings.photoRemove") }}
                </button>
              </div>
              <p v-if="photoError" class="settings__msg settings__msg--err" role="alert">{{ photoError }}</p>
              <p v-else class="settings__hint">{{ t("settings.photoHint") }}</p>
            </div>
          </div>
          <div class="fields fields--2-always">
            <div class="field">
              <label for="st-name">{{ t("register.firstName") }} <span class="req">*</span></label>
              <input id="st-name" v-model="profile.name" type="text" autocomplete="given-name" />
            </div>
            <div class="field">
              <label for="st-surname">{{ t("register.lastName") }} <span class="req">*</span></label>
              <input id="st-surname" v-model="profile.surname" type="text" autocomplete="family-name" />
            </div>
          </div>
          <div class="fields fields--2">
            <div class="field">
              <label for="st-phone">
                {{ t("register.phone") }}
                <span class="optional">{{ t("register.phoneOptional") }}</span>
              </label>
              <input
                id="st-phone"
                v-model="profile.phone"
                type="tel"
                autocomplete="tel"
                :placeholder="t('register.phonePlaceholder')"
              />
            </div>
            <div class="field">
              <label for="st-email-ro">{{ t("register.email") }}</label>
              <div class="settings__readonly">
                <input id="st-email-ro" :value="auth.user.email" type="email" readonly />
                <a href="#st-new-email" class="settings__link" @click.prevent="focusEmail">
                  {{ t("settings.change") }}
                </a>
              </div>
            </div>
          </div>
          <div class="field settings__role">
            <span class="settings__label">{{ t("register.role") }}</span>
            <RolePicker v-model="profile.role" name="st-role" :label="t('register.role')" />
          </div>
          <SaveRow :state="status.profile" :busy="busy.profile" />
        </div>
      </form>

      <!-- 2. Sign-in: password and email -->
      <form class="settings__section" novalidate @submit.prevent="savePassword">
        <div class="fieldset">
          <h2 class="fieldset__legend">{{ t("settings.passwordTitle") }}</h2>
          <div class="field">
            <label for="st-cur-pw">{{ t("settings.currentPassword") }}</label>
            <PasswordField id="st-cur-pw" v-model="pw.current" autocomplete="current-password" />
          </div>
          <div class="fields fields--2">
            <div class="field">
              <label for="st-new-pw">{{ t("settings.newPassword") }}</label>
              <PasswordField
                id="st-new-pw"
                v-model="pw.next"
                autocomplete="new-password"
                :placeholder="t('register.passwordHint')"
              />
            </div>
            <div class="field">
              <label for="st-rep-pw">{{ t("settings.repeatPassword") }}</label>
              <PasswordField id="st-rep-pw" v-model="pw.repeat" autocomplete="new-password" />
            </div>
          </div>
          <SaveRow
            :state="status.password"
            :busy="busy.password"
            :disabled="!pw.current || !pw.next || !pw.repeat"
            :label="t('settings.changePassword')"
          />
        </div>
      </form>

      <form class="settings__section" novalidate @submit.prevent="saveEmail">
        <div class="fieldset">
          <h2 class="fieldset__legend">{{ t("settings.emailTitle") }}</h2>
          <div class="fields fields--2">
            <div class="field">
              <label for="st-new-email">{{ t("settings.newEmail") }}</label>
              <input id="st-new-email" ref="emailInput" v-model="mail.email" type="email" autocomplete="email" />
            </div>
            <div class="field">
              <label for="st-mail-pw">{{ t("settings.password") }}</label>
              <PasswordField id="st-mail-pw" v-model="mail.password" autocomplete="current-password" />
            </div>
          </div>
          <SaveRow
            :state="status.email"
            :busy="busy.email"
            :disabled="!mail.email || !mail.password"
            :label="t('settings.changeEmail')"
          />
        </div>
      </form>

      <!-- 3. Business details, depending on the role -->
      <form class="settings__section" novalidate @submit.prevent="saveBusiness">
        <div class="fieldset">
          <h2 class="fieldset__legend">{{ t("settings.businessTitle") }}</h2>
          <p v-if="!auth.user.role" class="settings__hint">{{ t("settings.noRole") }}</p>
          <template v-else>
            <p class="settings__hint">{{ t("settings.businessNote") }}</p>
            <div class="fields fields--2">
              <div v-for="f in businessFields" :key="f" class="field" :class="{ 'settings__wide': f === 'address' || f === 'employer' }">
                <label :for="`st-${f}`">{{ t(`settings.fields.${f}`) }}</label>
                <!-- Employer: picked like in the project form; filled in when joining a firm -->
                <template v-if="f === 'employer'">
                  <CompanySelect
                    :id="`st-${f}`"
                    v-model="business.employer"
                    :own="ownFirmNames"
                    registered
                  />
                  <p class="field__hint">{{ t("settings.employerHint") }}</p>
                </template>
                <input
                  v-else
                  :id="`st-${f}`"
                  v-model="business[f]"
                  type="text"
                  :placeholder="PLACEHOLDERS[f] ? t(`settings.placeholders.${f}`) : ''"
                  :class="{ 'is-invalid': fieldErrors[f] }"
                  @input="fieldErrors[f] = ''"
                />
                <span v-if="fieldErrors[f]" class="field__error">{{ fieldErrors[f] }}</span>
              </div>
            </div>
            <SaveRow :state="status.business" :busy="busy.business" />
          </template>
        </div>
      </form>

      <!-- Firms: memberships, invites, join with a code, create -->
      <MyFirms />

      <!-- Phone reminders of the timer (Web Push) -->
      <PushSettings />

      <!-- 4. Privacy: export and delete -->
      <section class="settings__section">
        <div class="fieldset">
          <h2 class="fieldset__legend">{{ t("settings.privacyTitle") }}</h2>
          <div class="settings__row">
            <div>
              <strong>{{ t("settings.exportTitle") }}</strong>
              <p class="settings__hint">{{ t("settings.exportText") }}</p>
            </div>
            <button type="button" class="btn btn--outline" :disabled="busy.export" @click="exportData">
              <LoaderCircleIcon v-if="busy.export" :size="16" class="spin" />
              <DownloadIcon v-else :size="16" /> {{ t("settings.exportBtn") }}
            </button>
          </div>
          <p v-if="status.export" class="auth-error" role="alert">{{ status.export.text }}</p>

          <div class="settings__row settings__danger">
            <div>
              <strong>{{ t("settings.deleteTitle") }}</strong>
              <p class="settings__hint">{{ t("settings.deleteText") }}</p>
            </div>
            <button type="button" class="btn btn--danger" @click="openDelete">
              <Trash2Icon :size="16" /> {{ t("settings.deleteBtn") }}
            </button>
          </div>
        </div>
      </section>
    </template>

    <!-- Role change confirmation: needs the password -->
    <RoleChangeDialog
      v-model="showRole"
      :from="auth.user?.role ?? ''"
      :to="pendingRole"
      :owns-firm="ownedFirm"
      @done="status.profile = { ok: true, text: t('settings.saved') }"
      @cancel="profile.role = auth.user?.role ?? ''"
    />

    <!-- Delete confirmation: needs the password -->
    <Teleport to="body">
      <div v-if="showDelete" class="dialog" @mousedown.self="showDelete = false" @keydown.esc="showDelete = false">
        <form
          class="dialog__box"
          role="dialog"
          aria-modal="true"
          aria-labelledby="st-del-title"
          @submit.prevent="deleteAccount"
        >
          <h2 id="st-del-title" class="dialog__title">{{ t("settings.deleteConfirmTitle") }}</h2>
          <p class="dialog__text">{{ t("settings.deleteConfirmText") }}</p>
          <div class="field">
            <label for="st-del-pw">{{ t("settings.password") }}</label>
            <PasswordField id="st-del-pw" v-model="del.password" autocomplete="current-password" />
          </div>
          <p v-if="del.error" class="auth-error" role="alert">{{ del.error }}</p>
          <div class="dialog__actions">
            <button type="button" class="btn btn--outline" @click="showDelete = false">
              {{ t("confirm.cancel") }}
            </button>
            <button type="submit" class="btn btn--danger" :disabled="!del.password || busy.delete">
              <LoaderCircleIcon v-if="busy.delete" :size="16" class="spin" />
              {{ t("settings.deleteConfirm") }}
            </button>
          </div>
        </form>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { computed, h, nextTick, reactive, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import {
  ArrowLeftIcon,
  CameraIcon,
  CircleCheckIcon,
  DownloadIcon,
  LoaderCircleIcon,
  Trash2Icon,
} from "lucide-vue-next";
import { useAuthStore } from "../stores/auth";
import { useFirmsStore } from "../stores/firms";
import CompanySelect from "../components/CompanySelect.vue";
import MyFirms from "../components/MyFirms.vue";
import PushSettings from "../components/PushSettings.vue";
import PasswordField from "../components/PasswordField.vue";
import RoleChangeDialog from "../components/RoleChangeDialog.vue";
import RolePicker from "../components/RolePicker.vue";
import UserAvatar from "../components/UserAvatar.vue";
import { MAX_PHOTO_BYTES, MAX_SOURCE_BYTES, shrinkPhoto } from "../utils/images";

const { t } = useI18n();
const auth = useAuthStore();
const firms = useFirmsStore();
const router = useRouter();

// Which business fields each role fills in
const BUSINESS = ["company_name", "business_id", "vat_id", "iban", "address"];
const FIELDS_BY_ROLE = {
  employee: ["employer"],
  light_entrepreneur: ["invoicing_service"],
  self_employed: BUSINESS,
  freelancer: BUSINESS,
  company: BUSINESS,
};
const PLACEHOLDERS = { business_id: 1, vat_id: 1, iban: 1, invoicing_service: 1 };

const profile = reactive({ name: "", surname: "", phone: "", role: "" });
const business = reactive({});
const pw = reactive({ current: "", next: "", repeat: "" });
const mail = reactive({ email: "", password: "" });
const del = reactive({ password: "", error: "" });
const fieldErrors = reactive({});
const status = reactive({});
const busy = reactive({});
const showDelete = ref(false);
const showRole = ref(false);
const pendingRole = ref(""); // the role picked in the form, waiting for the password
// Firms the user works for (not one they own) are offered as employer
const ownFirmNames = computed(() =>
  firms.firms.filter((f) => f.my_status === "active" && f.my_role !== "owner").map((f) => f.name),
);
const ownedFirm = computed(() => firms.firms.find((f) => f.my_role === "owner")?.name ?? "");
const emailInput = ref(null);
const photoInput = ref(null);
const photoError = ref("");

const businessFields = computed(() => FIELDS_BY_ROLE[auth.user?.role] ?? []);

// Fill the forms from the signed-in user (also after it loads on a refresh)
watch(
  () => auth.user,
  (u) => {
    if (!u) return;
    Object.assign(profile, { name: u.name, surname: u.surname, phone: u.phone ?? "", role: u.role ?? "" });
    for (const f of [...BUSINESS, "employer", "invoicing_service"]) business[f] = u[f] ?? "";
  },
  { immediate: true },
);

// Save button with the result message next to it
const SaveRow = (props) =>
  h("div", { class: "settings__save" }, [
    props.state
      ? h(
          "p",
          { class: ["settings__msg", `settings__msg--${props.state.ok ? "ok" : "err"}`], role: "status" },
          [props.state.ok ? h(CircleCheckIcon, { size: 16 }) : null, props.state.text],
        )
      : null,
    h(
      "button",
      { type: "submit", class: "btn btn--primary", disabled: props.busy || props.disabled },
      [props.busy ? h(LoaderCircleIcon, { size: 16, class: "spin" }) : null, props.label || t("settings.save")],
    ),
  ]);
SaveRow.props = ["state", "busy", "disabled", "label"];

function errorText(e) {
  const detail = e?.response?.data?.detail;
  if (detail === "Invalid password") return t("settings.wrongPassword");
  if (detail === "Email already registered") return t("settings.emailTaken");
  if (detail === "Transfer or delete your firm first") return t("firm.mine.ownerDelete");
  return t("settings.error");
}

async function run(key, fn) {
  busy[key] = true;
  status[key] = null;
  try {
    await fn();
    status[key] = { ok: true, text: t("settings.saved") };
  } catch (e) {
    status[key] = { ok: false, text: e?.message?.startsWith("settings.") ? t(e.message) : errorText(e) };
  } finally {
    busy[key] = false;
  }
}

function saveProfile() {
  return run("profile", async () => {
    if (!profile.name.trim() || !profile.surname.trim()) throw new Error("settings.nameRequired");
    const { role, ...rest } = profile;
    const current = auth.user?.role;
    // The first role is picked freely; changing it is confirmed with the password
    await auth.updateMe(current ? rest : { ...rest, role: role || undefined });
    if (current && role && role !== current) {
      // Saving the profile refills the form from the user: keep the picked role while asking
      profile.role = pendingRole.value = role;
      showRole.value = true;
    }
  });
}

function savePassword() {
  return run("password", async () => {
    if (pw.next.length < 6) throw new Error("settings.passwordShort");
    if (pw.next !== pw.repeat) throw new Error("settings.passwordMismatch");
    await auth.changePassword(pw.current, pw.next);
    Object.assign(pw, { current: "", next: "", repeat: "" });
  });
}

function saveEmail() {
  return run("email", async () => {
    await auth.changeEmail(mail.email.trim(), mail.password);
    Object.assign(mail, { email: "", password: "" });
  });
}

function saveBusiness() {
  for (const f of businessFields.value) fieldErrors[f] = "";
  return run("business", async () => {
    const changes = Object.fromEntries(businessFields.value.map((f) => [f, business[f] ?? ""]));
    try {
      await auth.updateMe(changes);
    } catch (e) {
      // 422: mark the fields the server rejected
      const detail = e?.response?.data?.detail;
      if (Array.isArray(detail)) {
        for (const d of detail) {
          const f = d.loc?.[d.loc.length - 1];
          if (f in fieldErrors || businessFields.value.includes(f)) {
            fieldErrors[f] = t(f === "business_id" ? "settings.invalidBusinessId" : f === "iban" ? "settings.invalidIban" : "settings.error");
          }
        }
      }
      throw e;
    }
  });
}

// Uploads right away; the server crops, resizes and strips photo metadata
async function uploadPhoto(event) {
  const file = event.target.files?.[0];
  event.target.value = "";
  if (!file) return;
  photoError.value = "";
  if (file.size > MAX_SOURCE_BYTES) {
    photoError.value = t("settings.photoTooLarge");
    return;
  }
  busy.photo = true;
  try {
    const photo = await shrinkPhoto(file);
    if (photo.size > MAX_PHOTO_BYTES) {
      photoError.value = t("settings.photoTooLarge");
      return;
    }
    await auth.uploadAvatar(photo);
  } catch (e) {
    const code = e?.response?.status;
    photoError.value = t(code === 413 ? "settings.photoTooLarge" : code === 400 ? "settings.photoInvalid" : "settings.error");
  } finally {
    busy.photo = false;
  }
}

async function removePhoto() {
  photoError.value = "";
  busy.photo = true;
  try {
    await auth.removeAvatar();
  } catch {
    photoError.value = t("settings.error");
  } finally {
    busy.photo = false;
  }
}

async function exportData() {
  busy.export = true;
  status.export = null;
  try {
    await auth.exportData();
  } catch {
    status.export = { ok: false, text: t("settings.error") };
  } finally {
    busy.export = false;
  }
}

function focusEmail() {
  nextTick(() => {
    emailInput.value?.scrollIntoView({ behavior: "smooth", block: "center" });
    emailInput.value?.focus({ preventScroll: true });
  });
}

function openDelete() {
  Object.assign(del, { password: "", error: "" });
  showDelete.value = true;
}

async function deleteAccount() {
  busy.delete = true;
  del.error = "";
  try {
    await auth.deleteAccount(del.password);
    showDelete.value = false;
    router.push("/");
  } catch (e) {
    del.error = errorText(e);
  } finally {
    busy.delete = false;
  }
}
</script>
