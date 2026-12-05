import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import MealPlanServingsStepper, { parseServings } from "./MealPlanServingsStepper.vue";

function mountStepper(modelValue = 1, recipeServings = 4) {
  return mount(MealPlanServingsStepper, {
    props: { modelValue, recipeServings, name: "Pancakes" },
    attachTo: document.body,
    global: {
      mocks: { $globals: { icons: new Proxy({}, { get: (_, name) => String(name) }) } },
      stubs: {
        "v-icon": true,
        "SafeInlineHtml": { props: ["html"], template: "<span v-html=\"html\" />" },
      },
    },
  });
}

function emitted(wrapper: ReturnType<typeof mountStepper>) {
  return (wrapper.emitted("update:modelValue") ?? []).map(([value]) => value);
}

describe("parseServings", () => {
  test.each([
    ["3", 3],
    ["2.5", 2.5],
    ["2,5", 2.5],
    [" 1/2 ", 0.5],
    ["1 1/2", 1.5],
  ])("reads %s", (text, expected) => {
    expect(parseServings(text)).toBe(expected);
  });

  test.each(["", "abc", "1/0", "2 servings"])("rejects %j", (text) => {
    expect(parseServings(text)).toBeNull();
  });
});

describe("MealPlanServingsStepper", () => {
  test("steps whole servings", async () => {
    const wrapper = mountStepper(1, 4);
    const [minus, , plus] = wrapper.findAll("button");

    await plus!.trigger("click");
    await plus!.trigger("click");
    await minus!.trigger("click");

    // 4 servings -> 5 -> 6 -> 5
    expect(emitted(wrapper)).toEqual([5 / 4, 6 / 4, 5 / 4]);
    wrapper.unmount();
  });

  test("tapping the number lets you type an exact amount, kept with Enter", async () => {
    const wrapper = mountStepper(1, 4);

    await wrapper.find(".mp-servings__type").trigger("click");
    const input = wrapper.find("input");
    expect(input.exists()).toBe(true);
    expect((input.element as HTMLInputElement).value).toBe("4");

    await input.setValue("2.5");
    await input.trigger("keydown", { key: "Enter" });

    expect(emitted(wrapper)).toEqual([2.5 / 4]);
    expect(wrapper.find("input").exists()).toBe(false);
    wrapper.unmount();
  });

  test("Escape puts the old amount back", async () => {
    const wrapper = mountStepper(1, 4);

    await wrapper.find(".mp-servings__type").trigger("click");
    const input = wrapper.find("input");
    await input.setValue("10");
    await input.trigger("keydown", { key: "Escape" });

    expect(emitted(wrapper)).toEqual([]);
    expect(wrapper.find("input").exists()).toBe(false);
    expect(wrapper.find(".mp-servings__type").exists()).toBe(true);
    wrapper.unmount();
  });

  test("leaving the field keeps a valid amount and ignores anything else", async () => {
    const wrapper = mountStepper(1, 2);

    await wrapper.find(".mp-servings__type").trigger("click");
    await wrapper.find("input").setValue("1 1/2");
    await wrapper.find("input").trigger("blur");

    await wrapper.find(".mp-servings__type").trigger("click");
    await wrapper.find("input").setValue("lots");
    await wrapper.find("input").trigger("blur");

    expect(emitted(wrapper)).toEqual([1.5 / 2]);
    wrapper.unmount();
  });

  test("the reset button goes back to the recipe's own servings", async () => {
    const wrapper = mountStepper(2, 4);

    await wrapper.find(".mp-servings__type").trigger("click");
    const reset = wrapper.findAll("button").find(button => button.attributes("aria-label") === "Reset Servings Count");
    await reset!.trigger("click");

    expect(emitted(wrapper)).toEqual([1]);
    wrapper.unmount();
  });
});
