// Project price lists (hinnasto): quantities, labels and row amounts.
// Amounts here are a preview only; the server computes and stores the real ones.
import { formatMoney, hourUnits, intlLocale } from "./format";

const MAX_QTY = 1_000_000;

/** "12,5" / "12.5" / 12.5 -> 12.5; empty or invalid -> null. */
export function parseQty(value) {
  if (value === null || value === undefined) return null;
  if (typeof value === "number") return isFinite(value) && value >= 0 && value <= MAX_QTY ? value : null;
  const s = String(value).trim().replace(/\s/g, "").replace(",", ".");
  if (!s || !/^\d*\.?\d+$/.test(s)) return null;
  const n = Number(s);
  return n <= MAX_QTY ? n : null;
}

/** 12.5 -> "12,5" (fi), at most 3 decimals. */
export function formatQty(value, locale = "fi") {
  const n = parseQty(value);
  if (n === null) return "";
  return new Intl.NumberFormat(intlLocale(locale), { maximumFractionDigits: 3 }).format(n);
}

/** Main items and their sub-parts as one list: [{ item, parent, depth }]. */
export function flatItems(tree = []) {
  const out = [];
  for (const main of tree) {
    out.push({ item: main, parent: null, depth: 0 });
    for (const child of main.children || []) out.push({ item: child, parent: main, depth: 1 });
  }
  return out;
}

/** id -> item for every main item and sub-part. */
export function itemMap(tree = []) {
  return new Map(flatItems(tree).map(({ item }) => [item.id, item]));
}

/** "18,00 €/m²", "30,00 €/t", "15 %"; "" when the price is hidden or missing. */
export function priceLabel(item, locale = "fi", hourPrice = null) {
  if (!item) return "";
  if (item.kind === "pct") return item.price === null || item.price === undefined ? "" : `${formatQty(item.price, locale)} %`;
  const price = item.kind === "hourly" ? item.price ?? hourPrice : item.price;
  if (price === null || price === undefined) return "";
  const unit = item.kind === "hourly" ? hourUnits().h : item.unit;
  return unit ? `${formatMoney(price, locale)}/${unit}` : formatMoney(price, locale);
}

/** A saved report row's quantity as text: "12,5 m²"; hourly rows have none (their hours count). */
export function entryQtyLabel(entry, locale = "fi") {
  if (!entry?.item_name || entry.item_kind === "hourly") return "";
  const q = formatQty(entry.quantity, locale);
  return q ? `${q}${entry.item_unit ? " " + entry.item_unit : ""}` : "";
}

/** A saved report row's item: "VS5", "Kipsilisä (15 %)". */
export function entryItemLabel(entry, locale = "fi") {
  if (!entry?.item_name) return "";
  if (entry.item_kind === "pct" && entry.unit_price !== null && entry.unit_price !== undefined)
    return `${entry.item_name} (${formatQty(entry.unit_price, locale)} %)`;
  return entry.item_name;
}

/**
 * The € of a row being edited, the same way the server counts it:
 *   qty: quantity × price; hourly: hours × (item price or the project's hour price);
 *   pct: quantity × base item's price × % / 100.
 * null when it can't be counted (no item, price hidden, nothing entered).
 */
// Overtime premium on a row's hours (%): +50 % pays 1.5 × the hour price
export const OVERTIME_RATES = [50, 100, 200];
export const overtimeFactor = (entry) => 1 + (Number(entry?.overtime) || 0) / 100;

export function previewAmount(entry, items, hourPrice, parseHours) {
  const item = items.get(entry.price_item_id);
  if (!item) return null;
  if (item.kind === "hourly") {
    const price = item.price ?? hourPrice;
    const h = parseHours(entry.hours);
    return price === null || price === undefined || !h ? null : round2(h * price * overtimeFactor(entry));
  }
  const q = parseQty(entry.quantity);
  if (q === null || item.price === null || item.price === undefined) return null;
  if (item.kind === "pct") {
    const base = items.get(entry.base_item_id);
    if (!base || base.kind !== "qty" || base.price === null || base.price === undefined) return null;
    return round2((q * base.price * item.price) / 100);
  }
  return round2(q * item.price);
}

const round2 = (n) => Math.round(n * 100) / 100;
