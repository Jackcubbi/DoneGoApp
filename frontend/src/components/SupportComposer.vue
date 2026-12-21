<template>
  <form class="scomposer" @submit.prevent="send">
    <div v-if="previews.length" class="scomposer__thumbs">
      <span v-for="(p, i) in previews" :key="p.url" class="scomposer__thumb">
        <img :src="p.url" alt="" />
        <button type="button" :aria-label="t('support.removeImage')" @click="removeFile(i)">
          <XIcon :size="14" />
        </button>
      </span>
    </div>
    <p v-if="error" class="scomposer__error" role="alert">{{ error }}</p>
    <div class="scomposer__row">
      <label class="scomposer__attach" :title="t('support.attach')" :class="{ 'is-disabled': files.length >= 3 }">
        <ImagePlusIcon :size="20" />
        <span class="visually-hidden">{{ t("support.attach") }}</span>
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          multiple
          class="visually-hidden"
          :disabled="files.length >= 3 || busy"
          @change="addFiles"
        />
      </label>
      <slot name="tools" />
      <textarea
        ref="input"
        v-model="body"
        class="scomposer__input"
        rows="1"
        maxlength="5000"
        :placeholder="placeholder || t('support.writeMessage')"
        :aria-label="t('support.writeMessage')"
        @input="grow"
      />
      <button type="submit" class="scomposer__send" :disabled="busy || (!body.trim())" :aria-label="t('support.send')">
        <LoaderCircleIcon v-if="busy" :size="20" class="spin" />
        <SendHorizontalIcon v-else :size="20" />
      </button>
    </div>
  </form>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref } from "vue";
import { useI18n } from "vue-i18n";
import { ImagePlusIcon, LoaderCircleIcon, SendHorizontalIcon, XIcon } from "lucide-vue-next";
import { MAX_PHOTO_BYTES, MAX_SOURCE_BYTES, shrinkPhoto } from "../utils/images";

const props = defineProps({
  busy: { type: Boolean, default: false },
  placeholder: { type: String, default: "" },
});
const emit = defineEmits(["send"]);
const { t } = useI18n();

const body = ref("");
const files = ref([]);
const previews = ref([]);
const error = ref("");
const input = ref(null);

function grow() {
  const el = input.value;
  if (!el) return;
  el.style.height = "auto";
  el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
}

async function addFiles(event) {
  error.value = "";
  const picked = [...(event.target.files ?? [])];
  event.target.value = "";
  for (const file of picked) {
    if (files.value.length >= 3) break;
    if (file.size > MAX_SOURCE_BYTES) {
      error.value = t("settings.photoTooLarge");
      continue;
    }
    const small = await shrinkPhoto(file, 1600);
    if (small.size > MAX_PHOTO_BYTES) {
      error.value = t("settings.photoTooLarge");
      continue;
    }
    files.value.push(small);
    previews.value.push({ url: URL.createObjectURL(small) });
  }
}

function removeFile(i) {
  URL.revokeObjectURL(previews.value[i].url);
  files.value.splice(i, 1);
  previews.value.splice(i, 1);
}

function clear() {
  previews.value.forEach((p) => URL.revokeObjectURL(p.url));
  body.value = "";
  files.value = [];
  previews.value = [];
  error.value = "";
  nextTick(grow);
}

/** Put text in the box (canned replies). */
function insert(text) {
  body.value = body.value.trim() ? `${body.value.trim()}\n\n${text}` : text;
  nextTick(() => {
    grow();
    input.value?.focus();
  });
}

function send() {
  if (props.busy || !body.value.trim()) return;
  emit("send", { body: body.value.trim(), files: [...files.value], done: clear });
}

onBeforeUnmount(() => previews.value.forEach((p) => URL.revokeObjectURL(p.url)));

defineExpose({ insert });
</script>
