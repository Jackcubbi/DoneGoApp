<template>
  <div class="lang-switch">
    <div v-if="open" class="lang-switch__backdrop" @click="open = false" />
    <button
      type="button"
      class="lang-switch__btn"
      :class="{ 'lang-switch__btn--square': square }"
      :aria-label="t('nav.language')"
      :aria-expanded="open"
      @click="open = !open"
    >
      <GlobeIcon v-if="!square" :size="16" />
      <span>{{ LANGS[locale]?.display ?? locale.toUpperCase() }}</span>
    </button>
    <div
      v-if="open"
      class="lang-switch__menu"
      :class="{ 'lang-switch__menu--up': up }"
      role="listbox"
    >
      <button
        v-for="(lang, code) in LANGS"
        :key="code"
        type="button"
        role="option"
        class="lang-option"
        :class="{ 'lang-option--active': locale === code }"
        :aria-selected="locale === code"
        @click="choose(code)"
      >
        <span>{{ lang.flag }}</span>
        <span>{{ lang.name }}</span>
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { GlobeIcon } from "lucide-vue-next";
import { LANGS, setLocale } from "../utils/languages";

defineProps({
  square: { type: Boolean, default: false },
  up: { type: Boolean, default: false },
});

const { t, locale } = useI18n();
const open = ref(false);

function choose(code) {
  setLocale(locale, code);
  open.value = false;
}
</script>
