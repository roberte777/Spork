import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import ConnectedAppsPage from "./connected-apps.vue";

const mocks = vi.hoisted(() => ({
  getConnections: vi.fn(),
  revokeConnection: vi.fn(),
}));

vi.mock("~/composables/api", () => ({
  useUserApi: () => ({ oauth: { getConnections: mocks.getConnections, revokeConnection: mocks.revokeConnection } }),
}));

const HOUR = 3600 * 1000;

const claude = {
  id: "11111111-1111-4111-8111-111111111111",
  clientName: "Claude",
  approvedAt: new Date(Date.now() - 24 * HOUR).toISOString(),
  lastUsedAt: new Date(Date.now() - HOUR).toISOString(),
};
const unused = {
  id: "22222222-2222-4222-8222-222222222222",
  clientName: "Inspector",
  approvedAt: new Date(Date.now() - 2 * HOUR).toISOString(),
  lastUsedAt: null,
};

function mountPage() {
  return mount(ConnectedAppsPage, {
    global: {
      plugins: [createVuetify({ components })],
      stubs: {
        SettingsPageHeader: { template: "<header><slot /></header>" },
        SettingsSection: { props: ["title", "description"], template: "<section><p>{{ description }}</p><slot /></section>" },
        BaseDialog: {
          props: ["modelValue"],
          emits: ["confirm"],
          template: "<div v-if=\"modelValue\" class=\"dialog\"><slot /><button class=\"confirm\" @click=\"$emit('confirm')\">Confirm</button></div>",
        },
        BaseEmptyState: { props: ["message"], template: "<p>{{ message }}</p>" },
        AppLoader: true,
      },
      mocks: { $globals: { icons: {} } },
    },
  });
}

describe("Connected apps page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal("definePageMeta", vi.fn());
    vi.stubGlobal("useSeoMeta", vi.fn());
    mocks.getConnections.mockResolvedValue({ data: [claude, unused] });
    mocks.revokeConnection.mockResolvedValue({ data: claude });
  });

  afterEach(() => vi.unstubAllGlobals());

  test("lists each app with when it was last used", async () => {
    const wrapper = mountPage();
    await flushPromises();

    const rows = wrapper.findAll("li");
    expect(rows).toHaveLength(2);
    expect(rows[0]!.text()).toContain("Claude");
    expect(rows[0]!.text()).toContain("Last used 1 hour ago");
    expect(rows[1]!.text()).toContain("Inspector");
    expect(rows[1]!.text()).toContain("Not used yet");
    expect(wrapper.text()).toContain("You have 2 connected apps.");
  });

  test("revoking asks first, then removes the app", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.find("li button").trigger("click");
    expect(mocks.revokeConnection).not.toHaveBeenCalled();
    expect(wrapper.find(".dialog").text()).toContain("Claude");

    mocks.getConnections.mockResolvedValue({ data: [unused] });
    await wrapper.find(".dialog .confirm").trigger("click");
    await flushPromises();

    expect(mocks.revokeConnection).toHaveBeenCalledWith(claude.id);
    expect(wrapper.findAll("li")).toHaveLength(1);
    expect(wrapper.text()).not.toContain("Claude");
  });

  test("shows an empty state with no apps", async () => {
    mocks.getConnections.mockResolvedValue({ data: [] });
    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.findAll("li")).toHaveLength(0);
    expect(wrapper.text()).toContain("no apps connected yet");
  });
});
