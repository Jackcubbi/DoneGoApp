<template>
  <div class="wc-page">
    <div class="page-head">
      <div>
        <span class="eyebrow">{{ t("workCodes.count", workCodes.length) }}</span>
        <h1>{{ t("workCodes.title") }}</h1>
        <p class="page-head__sub">{{ t("workCodes.pageDesc") }}</p>
      </div>
    </div>

    <!-- Add own code -->
    <form class="wc-add" @submit.prevent="addCode">
      <label for="wc-new" class="hero__label">
        {{ t("workCodes.newCode", { n: nextCode }) }}
      </label>
      <div class="wc-add__row">
        <input
          id="wc-new"
          v-model="newDescription"
          type="text"
          :placeholder="t('workCodes.newPlaceholder')"
          autocomplete="off"
        />
        <button type="submit" class="btn btn--primary" :disabled="adding">
          <PlusIcon :size="17" />
          <span class="only-mobile">{{ t("workCodes.add") }}</span>
          <span class="only-desktop">{{ t("workCodes.addCode") }}</span>
        </button>
      </div>
      <p v-if="addError" class="wc-add__error">{{ addError }}</p>
    </form>

    <!-- What work codes are for: extra work, explained to the client by the code's name -->
    <section class="wc-help" :aria-label="t('workCodes.howTitle')">
      <h2 class="wc-help__title"><InfoIcon :size="17" /> {{ t("workCodes.howTitle") }}</h2>
      <ol class="wc-help__list">
        <li>{{ t("workCodes.how1") }}</li>
        <li>{{ t("workCodes.how2") }}</li>
        <li>{{ t("workCodes.how3") }}</li>
        <li>{{ t("workCodes.how4") }}</li>
      </ol>
    </section>

    <section class="wc-list">
      <div class="list-card">
        <div v-for="wc in workCodes" :key="wc.id" class="row row--static wc-row">
          <span class="wc-num">{{ wc.code }}</span>

          <template v-if="editingId === wc.id">
            <input
              ref="editInput"
              v-model="editDescription"
              type="text"
              class="wc-edit-input"
              :aria-label="t('workCodes.edit')"
              @keydown.enter.prevent="saveEdit(wc)"
              @keydown.esc="editingId = null"
            />
            <span class="row__end">
              <button
                type="button"
                class="icon-btn"
                :aria-label="t('workCodes.save')"
                @click="saveEdit(wc)"
              >
                <CheckIcon :size="16" />
              </button>
              <button
                type="button"
                class="icon-btn icon-btn--ghost"
                :aria-label="t('workCodes.cancel')"
                @click="editingId = null"
              >
                <XIcon :size="16" />
              </button>
            </span>
          </template>

          <template v-else>
            <span class="row__body wc-desc">{{ wc.description }}</span>
            <span class="row__end">
              <button
                type="button"
                class="icon-btn wc-edit-btn"
                :aria-label="t('workCodes.edit')"
                @click="startEdit(wc)"
              >
                <PencilIcon :size="15" />
                <span class="only-desktop">{{ t("workCodes.edit") }}</span>
              </button>
              <button
                type="button"
                class="icon-btn icon-btn--danger wc-del-btn"
                :aria-label="t('workCodes.delete')"
                @click="confirmRemove(wc.id)"
              >
                <Trash2Icon :size="15" />
              </button>
            </span>
          </template>
        </div>
        <p v-if="!workCodes.length" class="empty">{{ t("workCodes.noOwn") }}</p>
      </div>
    </section>
  </div>

  <ConfirmModal
    v-model="showDeleteModal"
    :title="t('workCodes.deleteConfirmTitle')"
    :message="t('workCodes.deleteConfirmMsg')"
    :confirm-label="t('workCodes.delete')"
    icon="trash"
    variant="danger"
    @confirm="removeCode"
    @cancel="showDeleteModal = false"
  />
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import {
  PencilIcon,
  Trash2Icon,
  CheckIcon,
  XIcon,
  PlusIcon,
  InfoIcon,
} from "lucide-vue-next";
import { useReportsStore } from "../stores/reports";
import ConfirmModal from "../components/ConfirmModal.vue";

const { t } = useI18n();
const store = useReportsStore();

const newDescription = ref("");
const adding = ref(false);
const addError = ref("");
const editingId = ref(null);
const editDescription = ref("");
const editInput = ref(null);
const showDeleteModal = ref(false);
const pendingDeleteId = ref(null);

const byCode = (a, b) => a.code - b.code;
const workCodes = computed(() => [...store.workCodes].sort(byCode));
const nextCode = computed(
  () => Math.max(0, ...workCodes.value.map((w) => w.code)) + 1,
);

onMounted(() => store.fetchWorkCodes());

async function addCode() {
  addError.value = "";
  const description = newDescription.value.trim();
  if (!description) {
    addError.value = t("workCodes.descRequired");
    return;
  }
  adding.value = true;
  try {
    await store.createWorkCode({ code: nextCode.value, description });
    newDescription.value = "";
  } catch (e) {
    addError.value = e.response?.data?.detail || t("workCodes.addError");
  } finally {
    adding.value = false;
  }
}

async function startEdit(wc) {
  editingId.value = wc.id;
  editDescription.value = wc.description;
  await nextTick();
  editInput.value?.[0]?.focus();
}

async function saveEdit(wc) {
  const description = editDescription.value.trim();
  if (!description) return;
  if (description !== wc.description) {
    await store.updateWorkCode(wc.id, { code: wc.code, description });
  }
  editingId.value = null;
}

function confirmRemove(id) {
  pendingDeleteId.value = id;
  showDeleteModal.value = true;
}

async function removeCode() {
  showDeleteModal.value = false;
  await store.deleteWorkCode(pendingDeleteId.value);
  pendingDeleteId.value = null;
}
</script>
