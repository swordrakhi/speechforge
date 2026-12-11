import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { spreadLabels } from "./layout";
import { TrendChart } from "./TrendChart";

describe("spreadLabels", () => {
  it("keeps separated labels where they are", () => {
    expect(spreadLabels([10, 50, 90], 16, 0, 200)).toEqual([10, 50, 90]);
  });
  it("pushes colliding labels apart and keeps the input order", () => {
    const out = spreadLabels([100, 102, 101], 16, 0, 300);
    const sorted = [...out].sort((a, b) => a - b);
    expect(sorted[1] - sorted[0]).toBeGreaterThanOrEqual(16);
    expect(sorted[2] - sorted[1]).toBeGreaterThanOrEqual(16);
    expect(out[0]).toBeLessThan(out[2]);
    expect(out[2]).toBeLessThan(out[1]);
  });
  it("stays inside the bottom bound", () => {
    const out = spreadLabels([195, 196, 197], 16, 0, 200);
    expect(Math.max(...out)).toBeLessThanOrEqual(200);
  });
});

const SERIES = [
  { key: "overall", label: "Overall", color: "var(--color-series-1)" },
  { key: "pacing", label: "Pacing", color: "var(--color-series-2)" },
];
const POINTS = [
  { id: "a", label: "Dec 1", detail: "Zoos", values: { overall: 60, pacing: 70 } },
  { id: "b", label: "Dec 2", detail: "Cars", values: { overall: 68, pacing: null } },
  { id: "c", label: "Dec 3", detail: "Homework", values: { overall: 75, pacing: 80 } },
];

describe("TrendChart", () => {
  it("shows a legend and reads each session with the arrow keys", () => {
    render(<TrendChart title="Scores" series={SERIES} points={POINTS} />);
    expect(screen.getByRole("button", { name: "Overall" })).toHaveAttribute("aria-pressed", "true");
    const chart = screen.getByRole("group", { name: /Scores/ });
    fireEvent.keyDown(chart, { key: "ArrowRight" });
    expect(screen.getByRole("status")).toHaveTextContent("Dec 1");
    expect(screen.getByRole("status")).toHaveTextContent("60Overall");
    fireEvent.keyDown(chart, { key: "ArrowRight" });
    expect(screen.getByRole("status")).toHaveTextContent("–Pacing"); // gap in a series
    fireEvent.keyDown(chart, { key: "Escape" });
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("toggles a series off but never the last one", () => {
    render(<TrendChart title="Scores" series={SERIES} points={POINTS} />);
    fireEvent.click(screen.getByRole("button", { name: "Pacing" }));
    expect(screen.getByRole("button", { name: "Pacing" })).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(screen.getByRole("button", { name: "Overall" }));
    expect(screen.getByRole("button", { name: "Overall" })).toHaveAttribute("aria-pressed", "true");
  });
});
