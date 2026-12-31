import test from "node:test";
import assert from "node:assert/strict";
import {
  params,
  quarterize,
  states,
  stateNames,
  money,
  careerFilters,
} from "../lib/data.ts";
test("filter parameters stay scoped and encode reserved characters", () => {
  const query = new URLSearchParams(
    params(
      { state: "DC", occupation: "AI & Data", metro: "", source: "usajobs" },
      true,
    ),
  );
  assert.equal(query.get("mode"), "demo");
  assert.equal(query.get("occupation"), "AI & Data");
  assert.equal(query.has("metro"), false);
  assert.equal(params({}, false), "");
  assert.equal(careerFilters({ start: "2025-01-01", state: "CA" }).state, "CA");
});
test("quarters preserve posting counts across years", () =>
  assert.deepEqual(
    quarterize([
      { month: "2024-11", count: 4 },
      { month: "2024-12", count: 3 },
      { month: "2025-01", count: 2 },
    ]),
    [
      { month: "2024 Q4", count: 7 },
      { month: "2025 Q1", count: 2 },
    ],
  ));
test("jurisdiction list and missing salary representation", () => {
  assert.equal(new Set(states).size, 51);
  assert.equal(stateNames[states.indexOf("DC")], "District of Columbia");
  assert.equal(money(null), "—");
  assert.equal(money(0), "$0");
});
