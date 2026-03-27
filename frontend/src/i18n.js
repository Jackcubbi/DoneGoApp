import { createI18n } from "vue-i18n";
import fi from "./locales/fi";
import en from "./locales/en";
import lv from "./locales/lv";
import et from "./locales/et";
import ru from "./locales/ru";

const savedLocale = localStorage.getItem("locale") || "fi";

export default createI18n({
  legacy: false,
  locale: savedLocale,
  fallbackLocale: "fi",
  messages: { fi, en, lv, et, ru },
});
