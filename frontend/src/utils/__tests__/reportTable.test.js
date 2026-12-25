import { describe, it, expect } from "vitest";
import { buildTable, reportColumns, reportHasPrices, rowCells, unitPriceLabel } from "../reportTable";
import { hourUnits } from "../format";

// Intl puts a no-break space before "€"
const plain = (s) => s.replace(/[  ]/g, " ");
const T = () => hourUnits().h;

const REPORT = {
  hour_price: 25,
  m2_price: 2,
  entries: [
    { day: "Ma", hours: "8", item_name: "VS5", item_kind: "qty", item_unit: "m²", quantity: "12", unit_price: 18, amount: 216, objects: "A-rappu" },
    { day: "Ma", hours: "4", area: "3", work_code: 12, amount: 106 },
    { day: "Ti", hours: "2", item_name: "Tuntityö", item_kind: "hourly", item_unit: "h", unit_price: 25, amount: 50 },
    { day: "Ti", hours: "1", item_name: "Kipsilisä", item_kind: "pct", item_unit: "m²", quantity: "10", unit_price: 15, amount: 27 },
    { day: "Ke", hours: "1.5", description: "Siivous ja roskat", amount: 37.5 },
    { day: "To", hours: "", area: "" },
  ],
};

describe("unitPriceLabel", () => {
  it("labels item rows by kind", () => {
    expect(plain(unitPriceLabel(REPORT.entries[0], REPORT))).toBe("18,00 €/m²");
    expect(plain(unitPriceLabel(REPORT.entries[2], REPORT))).toBe(`25,00 €/${T()}`);
    expect(unitPriceLabel(REPORT.entries[3], REPORT)).toBe("15 %");
  });
  it("shows the project prices a plain row uses", () => {
    expect(plain(unitPriceLabel(REPORT.entries[1], REPORT))).toBe(`25,00 €/${T()} · 2,00 €/m²`);
    expect(plain(unitPriceLabel(REPORT.entries[4], REPORT))).toBe(`25,00 €/${T()}`);
    expect(unitPriceLabel(REPORT.entries[1], { entries: [] })).toBe("");
  });
});

describe("rowCells", () => {
  it("fills the same columns for every kind of row", () => {
    const code = rowCells(REPORT.entries[1], REPORT, { codeLabel: (c) => `${c} – Siivous` });
    expect(code).toMatchObject({ qty: "3 m²", phase: "12 – Siivous", amount: 106 });
    const item = rowCells(REPORT.entries[0], REPORT);
    expect(item).toMatchObject({ qty: "12 m²", phase: "VS5", objects: "A-rappu", amount: 216 });
    expect(rowCells(REPORT.entries[3], REPORT).phase).toBe("Kipsilisä (15 %)");
    expect(rowCells(REPORT.entries[2], REPORT).qty).toBe("");
  });
});

describe("buildTable", () => {
  it("groups days, leaves blanks out and adds up", () => {
    const t = buildTable(REPORT);
    expect(t.days.map((d) => d.day)).toEqual(["Ma", "Ti", "Ke"]);
    expect(t.hours).toBe(16.5);
    expect(t.amount).toBe(436.5);
    expect(t.priced).toBe(true);
  });
  it("has no money when the server hid the prices", () => {
    const hidden = { entries: REPORT.entries.map((e) => ({ ...e, amount: null, unit_price: null })) };
    expect(buildTable(hidden).priced).toBe(false);
    expect(reportHasPrices(hidden)).toBe(false);
    expect(reportHasPrices(REPORT)).toBe(true);
  });
  it("shows Määrä only when some row has a quantity", () => {
    expect(buildTable(REPORT).hasQty).toBe(true);
    const hoursOnly = { entries: [{ day: "Ti", hours: "2", work_code: 19, objects: "7 kerros" }] };
    expect(buildTable(hoursOnly).hasQty).toBe(false);
  });
});

describe("overtime", () => {
  it("rows carry their premium and the table sums overtime hours per rate", () => {
    const t = buildTable({ week_number: 20, year: 2026, entries: [
      { day: "La", hours: "4", description: "Purku" },
      { day: "La", hours: "2", description: "Purku", overtime: 50 },
      { day: "Su", hours: "1.5", description: "Purku", overtime: 100 },
      { day: "Su", hours: "1", description: "Purku", overtime: 50 },
      { day: "Ma", description: "Ei tunteja", overtime: 50 },
    ] });
    expect(t.days.flatMap((d) => d.rows.map((r) => r.overtime))).toEqual([null, null, 50, 100, 50]);
    expect(t.overtime).toEqual([{ rate: 50, hours: 3 }, { rate: 100, hours: 1.5 }]);
    expect(t.hours).toBe(8.5);
  });
});

describe("report columns", () => {
  it("uses the saved switches in a fixed order", () => {
    expect(reportColumns({ columns: ["item", "hours"], entries: [] })).toEqual(["hours", "item"]);
    expect(buildTable({ columns: ["item"], entries: [] }).columns).toEqual(["item"]);
  });
  it("falls back to hours and item, plus overtime when a row has it", () => {
    expect(reportColumns({ entries: [{ day: "Ma", hours: "2" }] })).toEqual(["hours", "item"]);
    expect(reportColumns({ columns: [], entries: [{ day: "Ma", hours: "2", overtime: 50 }] })).toEqual([
      "hours",
      "overtime",
      "item",
    ]);
  });
});
