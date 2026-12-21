<template>
  <a v-if="src" :href="src" target="_blank" rel="noopener" class="sthread__img" :style="{ aspectRatio: `${width} / ${height}` }">
    <img :src="src" :alt="alt" loading="lazy" />
  </a>
  <span v-else class="sthread__img sthread__img--loading" :style="{ aspectRatio: `${width} / ${height}` }" />
</template>

<script>
// Screenshots need the sign-in token, so they are fetched as blobs.
// Kept for the whole session so the 10 s refresh does not download them again.
const cache = new Map();
</script>

<script setup>
import { onMounted, ref } from "vue";
import api from "../api";

const props = defineProps({
  id: { type: Number, required: true },
  width: { type: Number, default: 4 },
  height: { type: Number, default: 3 },
  alt: { type: String, default: "" },
});
const src = ref(cache.get(props.id) ?? "");

onMounted(async () => {
  if (src.value) return;
  try {
    const res = await api.get(`/support/attachments/${props.id}`, { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    cache.set(props.id, url);
    src.value = url;
  } catch {
    // leave the placeholder
  }
});
</script>
