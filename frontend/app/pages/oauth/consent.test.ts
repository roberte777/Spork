import { flushPromises, mount } from "@vue/test-utils";
import { reactive, ref } from "vue";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import ConsentPage from "./consent.vue";

const mocks = vi.hoisted(() => ({
  getRequest: vi.fn(),
  decide: vi.fn(),
  assign: vi.fn(),
}));

vi.mock("~/composables/api", () => ({
  useUserApi: () => ({ oauth: { getRequest: mocks.getRequest, decide: mocks.decide } }),
}));
// The card's doodles and logo don't matter here; keep its subtitle and body
vi.mock("~/components/Layout/AppAuthCard.vue", () => ({
  default: {
    props: ["title", "eyebrow", "subtitle"],
    template: "<section><h1>{{ title }}</h1><p class=\"subtitle\">{{ subtitle }}</p><slot /></section>",
  },
}));

function mountPage(query: Record<string, string> = { request: "signed.request.jwt" }) {
  vi.stubGlobal("useRoute", () => reactive({ query }));
  return mount(ConsentPage, {
    global: {
      plugins: [createVuetify({ components })],
      stubs: { AppLoader: true },
      mocks: { $globals: { icons: {} } },
    },
  });
}

describe("OAuth consent page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal("definePageMeta", vi.fn());
    vi.stubGlobal("useSeoMeta", vi.fn());
    vi.stubGlobal("useSporkAuth", () => ({ user: ref({ fullName: "Jamie Cook" }) }));
    vi.stubGlobal("location", { ...window.location, assign: mocks.assign });
    mocks.getRequest.mockResolvedValue({ data: { clientName: "Claude", redirectHost: "claude.ai" } });
    mocks.decide.mockResolvedValue({ data: { redirectUrl: "https://claude.ai/callback?code=abc&state=xyz" } });
  });

  afterEach(() => vi.unstubAllGlobals());

  test("names the client, where it returns to, and who is signed in", async () => {
    const wrapper = mountPage();
    await flushPromises();

    expect(mocks.getRequest).toHaveBeenCalledWith("signed.request.jwt");
    const text = wrapper.text();
    expect(text).toContain("Claude wants to use your Spork account.");
    expect(text).toContain("Afterwards you'll go back to claude.ai.");
    expect(text).toContain("Signed in as Jamie Cook");
    expect(text).toContain("Allow");
    expect(text).toContain("Deny");
  });

  test("allow approves and sends the browser back to the client", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.findAll("button").find(b => b.text() === "Allow")!.trigger("click");
    await flushPromises();

    expect(mocks.decide).toHaveBeenCalledWith("signed.request.jwt", true);
    expect(mocks.assign).toHaveBeenCalledWith("https://claude.ai/callback?code=abc&state=xyz");
  });

  test("deny refuses and sends the browser back to the client", async () => {
    mocks.decide.mockResolvedValue({ data: { redirectUrl: "https://claude.ai/callback?error=access_denied" } });
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.findAll("button").find(b => b.text() === "Deny")!.trigger("click");
    await flushPromises();

    expect(mocks.decide).toHaveBeenCalledWith("signed.request.jwt", false);
    expect(mocks.assign).toHaveBeenCalledWith("https://claude.ai/callback?error=access_denied");
  });

  test("an expired or invalid request shows an error and no choices", async () => {
    mocks.getRequest.mockResolvedValue({ data: null, error: {} });
    const wrapper = mountPage();
    await flushPromises();

    const text = wrapper.text();
    expect(text).toContain("This connection request has expired or isn't valid.");
    expect(text).not.toContain("Allow");
  });

  test("a missing request shows the error without asking the server", async () => {
    const wrapper = mountPage({});
    await flushPromises();

    expect(mocks.getRequest).not.toHaveBeenCalled();
    expect(wrapper.text()).toContain("This connection request has expired or isn't valid.");
  });

  test("a failed decision shows the error and doesn't leave the page", async () => {
    mocks.decide.mockResolvedValue({ data: null, error: {} });
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.findAll("button").find(b => b.text() === "Allow")!.trigger("click");
    await flushPromises();

    expect(mocks.assign).not.toHaveBeenCalled();
    expect(wrapper.text()).toContain("This connection request has expired or isn't valid.");
  });

  test("never sends the browser to a script URL", async () => {
    mocks.decide.mockResolvedValue({ data: { redirectUrl: "javascript:alert(document.domain)//?error=access_denied" } });
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.findAll("button").find(b => b.text() === "Deny")!.trigger("click");
    await flushPromises();

    expect(mocks.assign).not.toHaveBeenCalled();
    expect(wrapper.text()).toContain("This connection request has expired or isn't valid.");
  });

  test("inside another site's frame it offers no choices", async () => {
    vi.stubGlobal("top", {});
    const wrapper = mountPage();
    await flushPromises();

    expect(mocks.getRequest).not.toHaveBeenCalled();
    const text = wrapper.text();
    expect(text).toContain("this page only works in its own tab");
    expect(text).not.toContain("Allow");
  });
});
