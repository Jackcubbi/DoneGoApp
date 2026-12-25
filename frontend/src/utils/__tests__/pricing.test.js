import { describe, it, expect } from "vitest";
import { parseHours, totals } from "../format";
import {
  entryItemLabel,
  entryQtyLabel,
  flatItems,
  formatQty,
  itemMap,
  parseQty,
  previewAmount,
  priceLabel,
} from "../pricing";

const TREE = [
  { id: 1, code: "1", name: "VS5", kind: "qty", unit: "m²", price: 18, children: [
    { id: 2, name: "VS5 - XR66", kind: "qty", unit: "m²", price: 5.55 },
  ] },
  { id: 3, name: "Tuntityö", kind: "hourly", unit: null, price: null, children: [] },
  { id: 4, name: "Kipsilisä", kind: "pct", unit: null, price: 15, children: [] },
  { id: 5, name: "Kuljetus", kind: "qty", unit: "erä", price: 85, children: [] },
];
const items = itemMap(TREE);

describe("parseQty", () => {
  it.each([
    ["12", 12],
    ["12,5", 12.5],
    ["1 234,5", 1234.5],
    [" 0.25 ", 0.25],
    [7, 7],
    ["", null],
    [null, null],
    ["abc", null],
    ["-3", null],
    ["2000000", null],
  ])("%s -> %s", (input, out) => expect(parseQty(input)).toBe(out));
});

describe("labels", () => {
  it("formats quantities and prices in any unit", () => {
    expect(formatQty("12.5", "fi")).toBe("12,5");
    expect(priceLabel(TREE[0], "fi")).toMatch(/^18,00\s€\/m²$/);
    expect(priceLabel(TREE[3], "fi")).toMatch(/^85,00\s€\/erä$/);
    expect(priceLabel(TREE[1], "fi", 30)).toMatch(/^30,00\s€\/t$/);
    expect(priceLabel(TREE[2], "fi")).toBe("15 %");
    expect(priceLabel({ kind: "qty", unit: "m²", price: null }, "fi")).toBe("");
  });

  it("describes saved rows", () => {
    expect(entryQtyLabel({ item_name: "VS5", item_kind: "qty", quantity: "12.5", item_unit: "m²" }, "fi")).toBe("12,5 m²");
    expect(entryQtyLabel({ item_name: "Tunnit", item_kind: "hourly", quantity: null }, "fi")).toBe("");
    expect(entryItemLabel({ item_name: "Kipsilisä", item_kind: "pct", unit_price: 15 }, "fi")).toBe("Kipsilisä (15 %)");
    expect(entryItemLabel({ item_name: "Kipsilisä", item_kind: "pct", unit_price: null }, "fi")).toBe("Kipsilisä");
  });

  it("flattens the tree in order", () => {
    expect(flatItems(TREE).map((r) => [r.item.id, r.depth])).toEqual([[1, 0], [2, 1], [3, 0], [4, 0], [5, 0]]);
  });
});

describe("previewAmount (same rules as the server)", () => {
  const amt = (e, hourPrice = 30) => previewAmount(e, items, hourPrice, parseHours);
  it("quantity × price, whatever the unit", () => {
    expect(amt({ price_item_id: 1, quantity: "12" })).toBe(216);
    expect(amt({ price_item_id: 2, quantity: "5" })).toBe(27.75);
    expect(amt({ price_item_id: 5, quantity: "2" })).toBe(170);
    expect(amt({ price_item_id: 1, quantity: "" })).toBeNull();
  });
  it("hourly uses the row's hours and the project's rate", () => {
    expect(amt({ price_item_id: 3, hours: "2" })).toBe(60);
    expect(amt({ price_item_id: 3, hours: "2" }, null)).toBeNull();
  });
  it("overtime premium on hourly items, not on quantity items", () => {
    expect(amt({ price_item_id: 3, hours: "2", overtime: 50 })).toBe(90);
    expect(amt({ price_item_id: 3, hours: "2", overtime: 200 })).toBe(180);
    expect(amt({ price_item_id: 1, hours: "2", quantity: "12", overtime: 100 })).toBe(216);
  });
  it("percentage of a base item", () => {
    expect(amt({ price_item_id: 4, base_item_id: 1, quantity: "10" })).toBe(27);
    expect(amt({ price_item_id: 4, base_item_id: null, quantity: "10" })).toBeNull();
    expect(amt({ price_item_id: 4, base_item_id: 3, quantity: "10" })).toBeNull(); // not a quantity item
  });
  it("hidden prices give no amount", () => {
    const hidden = itemMap([{ id: 9, name: "X", kind: "qty", unit: "m²", price: null, children: [] }]);
    expect(previewAmount({ price_item_id: 9, quantity: "3" }, hidden, null, parseHours)).toBeNull();
  });
});

describe("totals with price-list rows", () => {
  it("adds the server's amounts for item rows and plain rows (overtime included)", () => {
    const reports = [{
      status: "saved", project_id: 1, entries: [
        { hours: "8", area: null, price_item_id: 1, item_name: "VS5", amount: 216 },
        { hours: "1", area: "2", price_item_id: null, amount: 40 },
        { hours: "1", price_item_id: 1, item_name: "VS5", amount: null }, // prices hidden
      ],
    }];
    const t = totals(reports);
    expect(t.earnings).toBe(216 + 40);
    expect(t.hours).toBe(10);
  });
});
