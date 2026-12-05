import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { ref } from "vue";
import RecipeActionMenu from "./RecipeActionMenu.vue";
import type { RecipeOut } from "~/lib/api/types/recipe";

vi.mock("~/composables/api", () => ({ useUserApi: () => ({ users: {} }) }));
vi.mock("~/composables/use-users", () => ({
  useUserSelfRatings: () => ({ userRatings: ref([]), refreshUserRatings: vi.fn() }),
}));
vi.mock("./RecipeTimeline.vue", () => ({ default: { render: () => null } }));

const recipe = { id: "recipe-1", slug: "pancakes", name: "Pancakes" } as RecipeOut;

function mountMenu(props: { open: boolean; loggedIn: boolean; canEdit?: boolean }) {
  return mount(RecipeActionMenu, {
    props: { recipe, slug: recipe.slug, name: recipe.name, recipeId: recipe.id, ...props },
    global: {
      mocks: { $globals: { icons: {} } },
      stubs: {
        BaseDialog: { template: "<div class=\"dialog\"><slot /></div>" },
        VBtn: { template: "<button class=\"btn\"><slot /></button>" },
        VIcon: true,
        VMenu: { template: "<div><slot name=\"activator\" :props=\"{}\" /></div>" },
      },
    },
  });
}

describe("RecipeActionMenu", () => {
  beforeEach(() => {
    vi.stubGlobal("useDisplay", () => ({ xs: ref(false) }));
    vi.stubGlobal("useSporkAuth", () => ({ user: ref(null) }));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  test("a signed-out reader gets the reading actions and no editor bar", () => {
    const wrapper = mountMenu({ open: false, loggedIn: false });

    expect(wrapper.find(".rp-actions").exists()).toBe(true);
    expect(wrapper.find(".rp-editbar").exists()).toBe(false);
    expect(wrapper.text()).toContain("More");
    expect(wrapper.text()).not.toContain("Favorite");
  });

  test("a signed-in reader gets favourite, timeline, edit and more, and no editor bar", () => {
    const wrapper = mountMenu({ open: false, loggedIn: true, canEdit: true });

    expect(wrapper.find(".rp-editbar").exists()).toBe(false);
    for (const label of ["Favorite", "Timeline", "Edit", "More"]) {
      expect(wrapper.text()).toContain(label);
    }
  });

  test("editing shows only the editor bar, with save as its last action", () => {
    const wrapper = mountMenu({ open: true, loggedIn: true, canEdit: true });

    expect(wrapper.find(".rp-actions").exists()).toBe(false);
    const buttons = wrapper.find(".rp-editbar").findAll(".btn");
    expect(buttons.at(-1)!.text()).toContain("Save");
  });
});
