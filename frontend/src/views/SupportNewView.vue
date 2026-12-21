<template>
  <div class="support support--narrow">
    <div class="topbar">
      <RouterLink to="/support" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ t("support.title") }}
      </RouterLink>
      <span class="eyebrow">{{ t("support.eyebrow") }}</span>
    </div>

    <!-- Step 1: common answers first -->
    <template v-if="step === 'faq'">
      <div class="page-head">
        <div>
          <h1>{{ t("support.faqTitle") }}</h1>
          <p class="page-head__sub">{{ t("support.faqText") }}</p>
        </div>
      </div>
      <div class="faq">
        <details v-for="(item, i) in faq" :key="i" class="faq__item">
          <summary>{{ item.q }}</summary>
          <p>{{ item.a }}</p>
          <RouterLink v-if="item.step" :to="`/guide#step-${item.step}`" class="faq__link">
            {{ t("support.openGuide") }} <ArrowRightIcon :size="14" />
          </RouterLink>
          <RouterLink v-else to="/settings" class="faq__link">
            {{ t("nav.settings") }} <ArrowRightIcon :size="14" />
          </RouterLink>
        </details>
      </div>
      <button type="button" class="btn btn--primary btn--lg btn--block support__continue" @click="step = 'form'">
        {{ t("support.notHelped") }}
      </button>
    </template>

    <!-- Step 2: the ticket -->
    <div v-else class="fieldset support__form">
      <h1 class="support__form-title">{{ t("support.newTicket") }}</h1>
      <div class="field">
        <label for="st-cat">{{ t("support.category") }}</label>
        <select id="st-cat" v-model="category" class="support__select">
          <option v-for="c in CATEGORIES" :key="c" :value="c">{{ t(`support.categories.${c}`) }}</option>
        </select>
      </div>
      <div class="field">
        <label for="st-subject">{{ t("support.subject") }} <span class="req">*</span></label>
        <input id="st-subject" v-model="subject" type="text" maxlength="120" :placeholder="t('support.subjectHint')" />
      </div>
      <div class="field">
        <label>{{ t("support.message") }} <span class="req">*</span></label>
        <SupportComposer :busy="busy" :placeholder="t('support.messageHint')" @send="submitWith" />
      </div>
      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
      <p class="settings__hint">{{ t("support.privacyHint") }}</p>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import { ArrowLeftIcon, ArrowRightIcon } from "lucide-vue-next";
import { useSupportStore } from "../stores/support";
import { faqFor } from "../content/faq";
import SupportComposer from "../components/SupportComposer.vue";

const CATEGORIES = ["question", "bug", "account", "billing", "idea"];

const { t, locale } = useI18n();
const router = useRouter();
const support = useSupportStore();

const step = ref("faq");
const category = ref("question");
const subject = ref("");
const busy = ref(false);
const error = ref("");
const faq = computed(() => faqFor(locale.value));

function errorText(e) {
  const status = e?.response?.status;
  if (status === 429) return t("support.tooMany");
  if (status === 413) return t("settings.photoTooLarge");
  if (status === 400) return t("settings.photoInvalid");
  return t("support.sendError");
}

async function submitWith({ body, files, done }) {
  error.value = "";
  if (!subject.value.trim()) {
    error.value = t("support.subjectRequired");
    return;
  }
  busy.value = true;
  try {
    const ticket = await support.create({ subject: subject.value.trim(), category: category.value, body, files });
    done();
    router.replace(`/support/${ticket.id}`);
  } catch (e) {
    error.value = errorText(e);
  } finally {
    busy.value = false;
  }
}

</script>
