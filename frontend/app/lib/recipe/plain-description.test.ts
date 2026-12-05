import { describe, expect, test } from "vitest";
import { plainDescription } from "./plain-description";

describe("plainDescription", () => {
  test.each([
    [null, ""],
    [undefined, ""],
    ["", ""],
    ["Ready in ~30 min, bake at >200°C in a #2 pan", "Ready in ~30 min, bake at >200°C in a #2 pan"],
    ["# Sunday pancakes\n\nFluffy and **golden**", "Sunday pancakes Fluffy and golden"],
    ["> Grandma's _favourite_ recipe", "Grandma's favourite recipe"],
    ["- flour\n* sugar\n+ eggs\n1. whisk\n2) fold", "flour sugar eggs whisk fold"],
    ["See [the blog](https://example.com) ![photo](a.png) for more", "See the blog for more"],
    ["~~Old~~ new and __improved__", "Old new and improved"],
    ["Use `baking soda`, not *powder*", "Use baking soda, not powder"],
    ["snake_case_name and 2*3*4 stay", "snake_case_name and 2*3*4 stay"],
    ["snake__case__name and a~~b~~c stay", "snake__case__name and a~~b~~c stay"],
    ["Serves 4 * 2 people", "Serves 4 * 2 people"],
    ["*one*, *two* and _three_", "one, two and three"],
    ["(**bold**) and **a** **b**", "(bold) and a b"],
    ["**Quick**\n_easy_ weeknight", "Quick easy weeknight"],
  ])("%j -> %j", (markdown, expected) => {
    expect(plainDescription(markdown)).toBe(expected);
  });

  // A regex lookbehind is a parse error on Safari before 16.4, which would break every chunk that imports this
  test("uses no regex lookbehind", () => {
    expect(plainDescription.toString()).not.toMatch(/\(\?<[!=]/);
  });
});
