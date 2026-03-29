<template>
  <div class="lang-fab">
    <!-- Backdrop to close menu on outside click -->
    <div v-if="open" class="lang-fab__backdrop" @click="open = false" />

    <!-- Options panel (appears above the button) -->
    <Transition name="lang-fab-slide">
      <div v-if="open" class="lang-fab__menu" role="listbox">
        <button
          v-for="(label, code) in LANGS"
          :key="code"
          class="lang-fab__option"
          :class="{ 'lang-fab__option--active': locale === code }"
          role="option"
          :aria-selected="locale === code"
          @click="select(code)"
        >
          <span>{{ label.flag }}</span>
          <span>{{ label.name }}</span>
        </button>
      </div>
    </Transition>

    <!-- FAB button -->
    <button
      class="lang-fab__btn"
      :class="{ 'lang-fab__btn--open': open }"
      aria-label="Language"
      @click="open = !open"
    >
      <GlobeIcon :size="20" />
      <span class="lang-fab__current">{{
        LANGS[locale]?.display ?? locale.toUpperCase()
      }}</span>
    </button>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { GlobeIcon } from "lucide-vue-next";

const { locale } = useI18n();
const open = ref(false);

const LANGS = {
  fi: { flag: "🇫🇮", name: "Suomi", display: "FI" },
  en: { flag: "🇬🇧", name: "English", display: "EN" },
  lv: { flag: "🇱🇻", name: "Latviešu", display: "LV" },
  et: { flag: "🇪🇪", name: "Eesti", display: "EE" },
  ru: { flag: "🇷🇺", name: "Русский", display: "RU" },
};

function select(code) {
  locale.value = code;
  localStorage.setItem("locale", code);
  open.value = false;
}
</script>
