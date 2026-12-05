import { mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, describe, expect, test } from "vitest";
import { nextTick } from "vue";
import { createVuetify } from "vuetify";
import SettingsTable from "./SettingsTable.vue";

const wrappers: VueWrapper[] = [];

afterEach(() => {
  wrappers.splice(0).forEach(w => w.unmount());
});

const headers = [
  { title: "Name", key: "name" },
  { title: "Recipes", key: "count" },
  { title: "Label", key: "label", sort: (a: { name: string } | null, b: { name: string } | null) => (a?.name ?? "").localeCompare(b?.name ?? "") },
];

const items = [
  { id: 1, name: "banana", count: 2, label: { name: "Produce" } },
  { id: 2, name: "apple", count: 10, label: { name: "Baking" } },
  { id: 3, name: "cherry", count: 1, label: { name: "Snacks" } },
];

function mountCards(props: Record<string, unknown> = {}) {
  const wrapper = mount(SettingsTable, {
    props: { headers, items, layout: "cards", ...props },
    global: {
      plugins: [createVuetify()],
      mocks: { $globals: { icons: { sortAscending: "asc", sortDescending: "desc", chevronDown: "down" } } },
      stubs: {
        BaseEmptyState: { template: "<div class=\"empty\" />" },
        AppLoader: { template: "<div />" },
        VSelect: {
          props: ["modelValue", "items", "itemValue"],
          emits: ["update:modelValue"],
          template: `<select class="sort" :value="modelValue ?? ''" @change="$emit('update:modelValue', $event.target.value || null)">
            <option value=""></option>
            <option v-for="i in items" :key="i.key" :value="i.key">{{ i.title }}</option>
          </select>`,
        },
        VBtn: {
          props: ["disabled"],
          emits: ["click"],
          template: "<button type=\"button\" class=\"dir\" :disabled=\"disabled\" @click=\"$emit('click')\" />",
        },
        VCheckboxBtn: { template: "<input type=\"checkbox\">" },
        VSpacer: { template: "<span />" },
        VIcon: { template: "<i />" },
        VExpandTransition: { template: "<div><slot /></div>" },
      },
    },
  });
  wrappers.push(wrapper);
  return wrapper;
}

function titles(wrapper: VueWrapper) {
  return wrapper.findAll(".sp-card__title").map(t => t.text());
}

describe("SettingsTable card mode", () => {
  test("keeps the given order until a sort is chosen", () => {
    const wrapper = mountCards();
    expect(titles(wrapper)).toEqual(["banana", "apple", "cherry"]);
  });

  test("the Sort select sorts by the chosen column, and the button flips the direction", async () => {
    const wrapper = mountCards();
    const select = wrapper.get("select.sort");

    await select.setValue("name");
    expect(titles(wrapper)).toEqual(["apple", "banana", "cherry"]);

    // Numbers sort as numbers, not as text ("10" after "2")
    await select.setValue("count");
    expect(titles(wrapper)).toEqual(["cherry", "banana", "apple"]);

    await wrapper.get("button.dir").trigger("click");
    await nextTick();
    expect(titles(wrapper)).toEqual(["apple", "banana", "cherry"]);

    // A column's own sort function is used, as in table mode; the direction carries over
    await select.setValue("label");
    expect(titles(wrapper)).toEqual(["cherry", "banana", "apple"]);
    await wrapper.get("button.dir").trigger("click");
    expect(titles(wrapper)).toEqual(["apple", "banana", "cherry"]);
  });

  test("the direction button is disabled until a column is chosen", () => {
    const wrapper = mountCards();
    expect(wrapper.get("button.dir").attributes("disabled")).toBeDefined();
  });

  test("shares its sort with the parent through v-model:sort-by", async () => {
    const wrapper = mountCards({ "sortBy": [{ key: "name", order: "desc" }], "onUpdate:sortBy": (v: unknown) => wrapper.setProps({ sortBy: v }) });
    expect(titles(wrapper)).toEqual(["cherry", "banana", "apple"]);

    await wrapper.get("select.sort").setValue("count");
    expect(wrapper.emitted("update:sortBy")!.at(-1)).toEqual([[{ key: "count", order: "desc" }]]);
    expect(titles(wrapper)).toEqual(["apple", "banana", "cherry"]);
  });

  test("search filters the cards", () => {
    const wrapper = mountCards({ search: "an" });
    expect(titles(wrapper)).toEqual(["banana"]);
  });

  test("hidden keys stay off the cards", () => {
    const wrapper = mountCards({ cardHiddenKeys: ["label"] });
    const card = wrapper.get(".sp-card");
    expect(card.text()).not.toContain("Label");
    expect(card.text()).toContain("Recipes");
  });
});
