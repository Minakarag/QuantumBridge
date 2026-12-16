import { describe, expect, it } from "vitest";
import { algorithmLabel, humanize, readinessColor, score } from "./format";
import { DEFAULT_LAYOUT, edgePath, placeNodes } from "./graphLayout";
import { slugify } from "./download";

describe("format", () => {
  it("humanizes enum values", () => {
    expect(humanize("key_establishment")).toBe("Key establishment");
    expect(humanize(null)).toBe("—");
  });
  it("labels algorithms with optional key size", () => {
    expect(algorithmLabel("RSA", 2048)).toBe("RSA-2048");
    expect(algorithmLabel("ML-KEM-768", null)).toBe("ML-KEM-768");
  });
  it("formats scores and colours", () => {
    expect(score(null)).toBe("n/a");
    expect(score(12.345)).toBe("12.3");
    expect(readinessColor(90)).toBe("#16a34a");
    expect(readinessColor(10)).toBe("#dc2626");
  });
  it("slugifies names", () => {
    expect(slugify("Example Bank (synthetic)")).toBe("example-bank-synthetic");
    expect(slugify("!!!")).toBe("organization");
  });
});

describe("graph layout", () => {
  const nodes = [
    { id: 1, column: 0, layer: 0 },
    { id: 2, column: 1, layer: 0 },
    { id: 3, column: 0, layer: 1 },
  ];

  it("places layers as rows and centres narrower rows", () => {
    const { placed, width, height } = placeNodes(nodes);
    expect(placed.get(1)!.y).toBe(placed.get(2)!.y);
    expect(placed.get(3)!.y).toBeGreaterThan(placed.get(1)!.y);
    const step = DEFAULT_LAYOUT.nodeWidth + DEFAULT_LAYOUT.hGap;
    expect(placed.get(3)!.x).toBe(DEFAULT_LAYOUT.padding + step / 2);
    expect(width).toBeGreaterThan(0);
    expect(height).toBeGreaterThan(0);
  });

  it("is deterministic", () => {
    expect([...placeNodes(nodes).placed.entries()]).toEqual([...placeNodes(nodes).placed.entries()]);
  });

  it("handles empty graphs", () => {
    expect(placeNodes([]).placed.size).toBe(0);
  });

  it("draws downward and upward edges", () => {
    const { placed } = placeNodes(nodes);
    expect(edgePath(placed.get(1)!, placed.get(3)!)).toMatch(/^M/);
    expect(edgePath(placed.get(3)!, placed.get(1)!)).toMatch(/^M/);
  });
});
