<template>
  <div class="firm-picker">
    <div v-if="modelValue" class="firm-picker__chosen">
      <BriefcaseIcon :size="18" class="firm-picker__chosen-icon" />
      <span class="firm-picker__text">
        <strong>{{ modelValue.name }}</strong>
        <small v-if="modelValue.business_id">{{ modelValue.business_id }}</small>
      </span>
      <button type="button" class="icon-btn" :aria-label="t('firm.search.clear')" @click="choose(null)">
        <XIcon :size="16" />
      </button>
    </div>

    <template v-else>
      <div class="firm-picker__box">
        <SearchIcon :size="18" class="firm-picker__icon" aria-hidden="true" />
        <input
          :id="inputId"
          ref="input"
          v-model="query"
          type="text"
          role="combobox"
          autocomplete="off"
          aria-autocomplete="list"
          :aria-expanded="showList ? 'true' : 'false'"
          :aria-controls="listId"
          :aria-activedescendant="showList && active >= 0 ? `${listId}-${active}` : undefined"
          :placeholder="t('firm.search.placeholder')"
          @focus="open = true"
          @blur="open = false"
          @keydown.down.prevent="move(1)"
          @keydown.up.prevent="move(-1)"
          @keydown.enter="onEnter"
          @keydown.esc="open = false"
        />
        <LoaderCircleIcon v-if="loading" :size="18" class="spin firm-picker__spinner" aria-hidden="true" />
      </div>

      <ul v-if="showList" :id="listId" role="listbox" class="firm-picker__list">
        <li
          v-for="(f, i) in results"
          :id="`${listId}-${i}`"
          :key="f.id"
          role="option"
          :aria-selected="i === active ? 'true' : 'false'"
          :class="{ 'is-active': i === active }"
          @mousedown.prevent="choose(f)"
          @mouseenter="active = i"
        >
          <BriefcaseIcon :size="16" class="firm-picker__row-icon" aria-hidden="true" />
          <span class="firm-picker__text">
            <strong>{{ f.name }}</strong>
            <small v-if="f.business_id">{{ f.business_id }}</small>
          </span>
        </li>
      </ul>
      <p v-else-if="open && searched && !loading" class="firm-picker__none" role="status">
        {{ error === "rate" ? t("firm.search.rate") : t("firm.search.none") }}
      </p>
    </template>
  </div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { BriefcaseIcon, LoaderCircleIcon, SearchIcon, XIcon } from "lucide-vue-next";
import api from "../api";
import { useSearch } from "../utils/useSearch";

// Search registered firms by name or Y-tunnus and pick one. v-model: {id, name, business_id} | null.
const props = defineProps({
  modelValue: { type: Object, default: null },
  inputId: { type: String, default: "firm-picker" },
});
const emit = defineEmits(["update:modelValue"]);
const { t } = useI18n();

const listId = `${props.inputId}-list`;
const input = ref(null);
const open = ref(false);
const active = ref(-1);

const { query, results, loading, searched, error, clear } = useSearch(
  async (q) => (await api.get("/firms/search", { params: { q } })).data,
);

const showList = computed(() => open.value && results.value.length > 0);
watch(results, () => (active.value = results.value.length ? 0 : -1));

function move(step) {
  if (!results.value.length) return;
  open.value = true;
  active.value = (active.value + step + results.value.length) % results.value.length;
}

function onEnter(e) {
  // Pick the highlighted firm instead of submitting the surrounding form
  if (showList.value && active.value >= 0) {
    e.preventDefault();
    choose(results.value[active.value]);
  }
}

function choose(firm) {
  emit("update:modelValue", firm);
  open.value = false;
  if (firm) {
    clear();
  } else {
    // Back to the search box, ready to type
    setTimeout(() => input.value?.focus());
  }
}
</script>
