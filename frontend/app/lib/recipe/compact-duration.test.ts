import { describe, expect, test } from "vitest";
import { compactDuration } from "./compact-duration";

describe("compactDuration", () => {
  test.each([
    [null, ""],
    [0, ""],
    [300, "5 min"],
    [3600, "1 hr"],
    [5400, "1 hr 30 min"],
    [20, "1 min"],
  ])("%s seconds -> %s", (seconds, expected) => {
    expect(compactDuration(seconds, "en-US")).toBe(expected);
  });
});
