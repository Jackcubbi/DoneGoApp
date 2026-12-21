<template>
  <div>
    <RouterLink to="/admin/support" class="back-link-sm">
      <ArrowLeftIcon :size="15" /> {{ t("support.inbox") }}
    </RouterLink>

    <form class="admin-card canned-form" novalidate @submit.prevent="save">
      <h2 class="admin-card__title">{{ form.id ? t("support.cannedEdit") : t("support.cannedNew") }}</h2>
      <div class="field">
        <label for="cn-title">{{ t("support.cannedTitle") }}</label>
        <input id="cn-title" v-model="form.title" type="text" maxlength="80" />
      </div>
      <div class="field">
        <label for="cn-body">{{ t("support.message") }}</label>
        <textarea id="cn-body" v-model="form.body" rows="4" maxlength="5000" />
      </div>
      <div class="settings__save">
        <p v-if="msg" class="settings__msg settings__msg--err" role="alert">{{ msg }}</p>
        <button v-if="form.id" type="button" class="btn btn--outline" @click="reset">{{ t("confirm.cancel") }}</button>
        <button type="submit" class="btn btn--primary" :disabled="!form.title.trim() || !form.body.trim() || busy">
          {{ t("settings.save") }}
        </button>
      </div>
    </form>

    <section class="admin-card">
      <h2 class="admin-card__title">{{ t("support.canned") }}</h2>
      <p v-if="!items.length" class="admin-card__foot">{{ t("support.cannedEmpty") }}</p>
      <ul v-else class="canned-list">
        <li v-for="c in items" :key="c.id">
          <div>
            <strong>{{ c.title }}</strong>
            <p>{{ c.body }}</p>
          </div>
          <div class="canned-list__actions">
            <button type="button" class="btn btn--outline btn--sm" @click="edit(c)">
              <PencilIcon :size="14" /> {{ t("support.edit") }}
            </button>
            <button type="button" class="btn btn--outline btn--sm" @click="remove(c)">
              <Trash2Icon :size="14" /> {{ t("settings.photoRemove") }}
            </button>
          </div>
        </li>
      </ul>
    </section>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { useI18n } from "vue-i18n";
import { ArrowLeftIcon, PencilIcon, Trash2Icon } from "lucide-vue-next";
import { useSupportStore } from "../../stores/support";

const { t } = useI18n();
const support = useSupportStore();
const items = ref([]);
const form = reactive({ id: null, title: "", body: "" });
const busy = ref(false);
const msg = ref("");

async function load() {
  items.value = await support.canned();
}

function reset() {
  Object.assign(form, { id: null, title: "", body: "" });
}

function edit(c) {
  Object.assign(form, c);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function save() {
  busy.value = true;
  msg.value = "";
  try {
    await support.saveCanned(form);
    reset();
    await load();
  } catch {
    msg.value = t("settings.error");
  } finally {
    busy.value = false;
  }
}

async function remove(c) {
  await support.deleteCanned(c.id);
  if (form.id === c.id) reset();
  await load();
}

onMounted(load);
</script>
