export const LANGS = {
  fi: { flag: "🇫🇮", name: "Suomi", display: "FI" },
  en: { flag: "🇬🇧", name: "English", display: "EN" },
  lv: { flag: "🇱🇻", name: "Latviešu", display: "LV" },
  et: { flag: "🇪🇪", name: "Eesti", display: "EE" },
  ru: { flag: "🇷🇺", name: "Русский", display: "RU" },
};

/** Switch the UI language and remember it. `locale` is the i18n locale ref. */
export function setLocale(locale, code) {
  locale.value = code;
  localStorage.setItem("locale", code);
  document.documentElement.lang = code;
}
