// The report's universal table: the same rows with or without prices.
// Columns: Päivä | Tunnit | Määrä | Työalue | Työvaihe / Nimike (+ à-hinta | Summa).
// Mirrors backend/app/services/report_table.py; amounts come from the server.
import { entryM2, formatHours, formatMoney, hourUnits, parseHours } from "./format";
import { entryItemLabel, entryQtyLabel, formatQty, parseQty } from "./pricing";

export const DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"];

export const isBlankEntry = (e) =>
  !e.hours && !e.area && !e.objects && !e.description && !e.work_code && !e.item_name;

const has = (v) => v !== null && v !== undefined;

/** "18,00 €/m²", "30,00 €/t", "15 %" for an item row; "25,00 €/t · 2,00 €/m²" for a plain row. */
export function unitPriceLabel(entry, report, locale = "fi") {
  const t = hourUnits().h;
  if (entry.item_name) {
    const p = entry.unit_price;
    if (!has(p)) return "";
    if (entry.item_kind === "pct") return `${formatQty(p, locale)} %`;
    if (entry.item_kind === "hourly") return `${formatMoney(p, locale)}/${t}`;
    return entry.item_unit ? `${formatMoney(p, locale)}/${entry.item_unit}` : formatMoney(p, locale);
  }
  const parts = [];
  if (parseHours(entry.hours) > 0 && report?.hour_price) parts.push(`${formatMoney(report.hour_price, locale)}/${t}`);
  if ((parseQty(entry.area) || 0) > 0 && report?.m2_price) parts.push(`${formatMoney(report.m2_price, locale)}/m²`);
  return parts.join(" · ");
}

/** One row's cells; `codeLabel(code)` gives "12 – Siivous". Empty strings show as "–". */
export function rowCells(entry, report, { codeLabel = String, locale = "fi" } = {}) {
  const h = parseHours(entry.hours);
  const area = parseQty(entry.area);
  return {
    hours: h ? formatHours(h) : "",
    qty: entry.item_name ? entryQtyLabel(entry, locale) : area ? `${formatQty(area, locale)} m²` : entry.area || "",
    objects: entry.objects || "",
    phase: entry.item_name
      ? entryItemLabel(entry, locale)
      : entry.work_code
        ? codeLabel(entry.work_code)
        : entry.description || "",
    unitPrice: unitPriceLabel(entry, report, locale),
    amount: has(entry.amount) ? Number(entry.amount) : null,
    overtime: h && entry.overtime ? Number(entry.overtime) : null, // premium on the hours (%)
    tracked: !!entry.time_entry_id, // booked by the timer (Ajastin)
  };
}

export const REPORT_COLUMNS = ["hours", "overtime", "item"];

/** The report's switched-on columns; older reports: hours and item, plus overtime if used. */
export function reportColumns(report) {
  const saved = (report?.columns || []).filter((c) => REPORT_COLUMNS.includes(c));
  if (saved.length) return REPORT_COLUMNS.filter((c) => saved.includes(c));
  const ot = (report?.entries || []).some((e) => e.overtime);
  return ot ? ["hours", "overtime", "item"] : ["hours", "item"];
}

/** Days that have work, their rows, and the week's totals. */
export function buildTable(report, opts = {}) {
  const byDay = Object.fromEntries(DAYS.map((d) => [d, []]));
  for (const e of report?.entries || []) if (byDay[e.day] && !isBlankEntry(e)) byDay[e.day].push(e);
  let hours = 0;
  let m2 = 0;
  let amount = 0;
  let priced = false;
  const overtime = {}; // premium % → hours (included in the hours total)
  const days = DAYS.filter((d) => byDay[d].length).map((day) => ({
    day,
    rows: byDay[day].map((e) => {
      const cells = rowCells(e, report, opts);
      hours += parseHours(e.hours);
      if (cells.overtime) overtime[cells.overtime] = (overtime[cells.overtime] || 0) + parseHours(e.hours);
      m2 += entryM2(e);
      if (cells.amount !== null) {
        amount += cells.amount;
        priced = true;
      }
      return { entry: e, ...cells };
    }),
  }));
  // Määrä is shown only when some row has a quantity (m² or a price-list unit)
  const hasQty = days.some((d) => d.rows.some((r) => r.qty));
  // m² total: plain rows and whole m² items (sub-parts are stages on the same m²)
  return {
    days, hours, m2: Math.round(m2 * 1000) / 1000, amount: Math.round(amount * 100) / 100, priced, hasQty,
    columns: reportColumns(report),
    overtime: Object.entries(overtime).map(([rate, h]) => ({ rate: Number(rate), hours: h })).sort((a, b) => a.rate - b.rate),
  };
}

/** May this report be shown with prices? (Hidden prices come back as null from the server.) */
export function reportHasPrices(report) {
  if (!report) return false;
  if (has(report.hour_price) || has(report.m2_price)) return true;
  return (report.entries || []).some((e) => has(e.amount) || has(e.unit_price));
}
