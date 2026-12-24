// Shared formatting helpers for the redesigned views.
import i18n from "../i18n";

/** Work time units in the current language: { h: "t", min: "min" } in Finnish. */
export function hourUnits() {
  const t = i18n.global.t;
  return { h: t("units.h"), min: t("units.min") };
}

// vue-i18n locale code -> Intl locale
const INTL_LOCALES = {
  fi: "fi-FI",
  en: "en-GB",
  ru: "ru-RU",
  lv: "lv-LV",
  et: "et-EE",
};

export function intlLocale(locale) {
  return INTL_LOCALES[locale] ?? "fi-FI";
}

/** 10637.5 -> "10 637,50 €" (fi). */
export function formatMoney(value, locale = "fi") {
  const n = Number(value) || 0;
  return new Intl.NumberFormat(intlLocale(locale), {
    style: "currency",
    currency: "EUR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(n);
}

/** 425.5 -> "425.5", 116 -> "116" (no trailing zeros, max 2 decimals). */
export function formatNumber(value) {
  const n = Number(value) || 0;
  return String(Math.round(n * 100) / 100);
}

/** Hours as stored ("7.5"), typed ("7,5", "7:30") or a number -> 7.5; anything else -> 0. */
export function parseHours(value) {
  if (typeof value === "number") return isFinite(value) ? value : 0;
  const s = String(value ?? "").trim();
  const clock = /^(\d{1,2}):([0-5]\d)$/.exec(s);
  if (clock) return Number(clock[1]) + Number(clock[2]) / 60;
  const n = parseFloat(s.replace(",", "."));
  return isNaN(n) ? 0 : n;
}

/** 7.5 -> { h: 7, m: 30 } (rounded to whole minutes). */
export function hoursParts(value) {
  const total = Math.round(parseHours(value) * 60);
  return { h: Math.floor(total / 60), m: total % 60 };
}

/** 7.5 -> "7 t 30 min" (fi) / "7 h 30 min" (en), 8 -> "8 t", 0.25 -> "15 min", 0 -> "0 t". */
export function formatHours(value) {
  const { h, m } = hoursParts(value);
  const u = hourUnits();
  if (h && m) return `${h} ${u.h} ${m} ${u.min}`;
  return m ? `${m} ${u.min}` : `${h} ${u.h}`;
}

/** ISO string -> "20.12.2026". */
export function formatDate(iso, locale = "fi") {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString(intlLocale(locale), {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

/** Server times are UTC without a zone ("2026-12-21T10:00:00"): read them as UTC. */
export function parseUtc(iso) {
  if (!iso) return null;
  return new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : `${iso}Z`);
}

/** UTC ISO string -> "21.12.2026 12.00" in the user's time zone. */
export function formatDateTime(iso, locale = "fi") {
  const d = parseUtc(iso);
  if (!d) return "";
  return d.toLocaleString(intlLocale(locale), {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** ISO-8601 week number and its year for a date. */
export function isoWeek(date = new Date()) {
  const d = new Date(
    Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()),
  );
  const dayNum = d.getUTCDay() || 7;
  d.setUTCDate(d.getUTCDate() + 4 - dayNum);
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  const week = Math.ceil(((d - yearStart) / 86400000 + 1) / 7);
  return { week, year: d.getUTCFullYear() };
}

/**
 * Two-letter badge for a project or person:
 *   "Lattian Rakennus" -> "LR", "IV huoneet ..." -> "IV", "FAB8" -> "F8".
 */
export function initials(name) {
  const words = String(name ?? "")
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  if (!words.length) return "?";
  const first = words[0];
  // Short all-caps first word (e.g. "IV") is already an abbreviation.
  if (first.length <= 3 && first === first.toUpperCase() && /\p{L}/u.test(first))
    return first.slice(0, 2);
  if (words.length > 1)
    return (first[0] + words[1][0]).toUpperCase();
  const last = first[first.length - 1];
  return (first[0] + (/\d/.test(last) ? last : first[1] ?? "")).toUpperCase();
}

const FINAL = ["saved", "sent"];

/** Reports that count towards totals (drafts are excluded). */
export function countable(reports) {
  return reports.filter((r) => FINAL.includes(r.status));
}

const M2_UNITS = ["m²", "m2"];

/**
 * A row's square metres for the m² totals: a plain row's m², or the quantity of a whole
 * price-list item measured in m². Sub-parts (stages on the same m²), other units, hourly
 * and % rows add nothing, so one floor is never counted several times. `isPart` overrides
 * the saved flag (the report editor knows it from the price list); unknown counts nothing.
 */
export function entryM2(e, isPart) {
  if (!e) return 0;
  if (!e.item_name && !e.price_item_id) return parseHours(e.area);
  const part = isPart ?? (e.item_part === 1 ? true : e.item_part === 0 ? false : null);
  const unit = String(e.item_unit ?? "").trim().toLowerCase();
  if (e.item_kind === "qty" && part === false && M2_UNITS.includes(unit)) return parseHours(e.quantity);
  return 0;
}

function sumEntries(report, field) {
  return report.entries.reduce((a, e) => a + parseHours(e[field]), 0);
}

/** Totals for a set of reports; projects give the prices. */
export function totals(reports, projects) {
  const byId = new Map(projects.map((p) => [p.id, p]));
  let hours = 0;
  let area = 0;
  let earnings = 0;
  for (const r of countable(reports)) {
    const p = byId.get(r.project_id);
    hours += sumEntries(r, "hours");
    area += r.entries.reduce((a, e) => a + entryM2(e), 0);
    for (const e of r.entries) {
      // A price-list row carries its own amount (null when prices are hidden)
      if (e.price_item_id || e.item_name) earnings += Number(e.amount) || 0;
      else
        earnings +=
          parseHours(e.hours) * (parseFloat(p?.hour_price) || 0) +
          parseHours(e.area) * (parseFloat(p?.m2_price) || 0);
    }
  }
  return { hours, area, earnings };
}

/** Newest first: year, week, then id. */
export function sortReports(reports) {
  return [...reports].sort(
    (a, b) => b.year - a.year || b.week_number - a.week_number || b.id - a.id,
  );
}

/** Only same-site paths are allowed as a post-login target. */
export function safeRedirect(value) {
  return typeof value === "string" && value.startsWith("/") && !value.startsWith("//") ? value : "/dashboard";
}
