import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { createI18n } from "vue-i18n";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import messages from "@/lang/messages/en-US.json";
import UserProfileAssistantCard from "./UserProfileAssistantCard.vue";

const URL = "https://spork.example.com/mcp";

let subPath = "";

function mountCard(props: { url?: string | null; oauthAvailable: boolean; advanced?: boolean }) {
  return mount(UserProfileAssistantCard, {
    props: { url: URL, advanced: false, ...props },
    global: {
      plugins: [
        createVuetify({ components }),
        createI18n({ legacy: false, locale: "en-US", messages: { "en-US": messages } }),
      ],
      stubs: {
        AppButtonCopy: { props: ["copyText"], template: "<button class=\"copy\" :data-copy=\"copyText\">Copy</button>" },
        DocLink: { props: ["link"], template: "<a class=\"doc\" :href=\"link\">Docs</a>" },
      },
      mocks: { $globals: { icons: {} } },
    },
  });
}

function copied(wrapper: ReturnType<typeof mountCard>) {
  return wrapper.findAll(".copy").map(button => button.attributes("data-copy"));
}

describe("Connect an AI assistant card", () => {
  beforeEach(() => {
    subPath = "";
    vi.stubGlobal("useRuntimeConfig", () => ({ public: { SUB_PATH: subPath } }));
  });

  test("with OAuth, shows the URL and how to add it to claude.ai and Claude Code", () => {
    const wrapper = mountCard({ oauthAvailable: true });
    const text = wrapper.text();

    expect(text).toContain(URL);
    expect(text).toContain("Add custom connector");
    expect(text).toContain("Claude Code");
    expect(text).not.toContain("Add custom MCP server");
    expect(text).not.toContain("can't connect");

    expect(copied(wrapper)).toEqual([
      URL,
      `claude mcp add --transport http spork ${URL}`,
      `claude mcp add --transport http spork ${URL} --header "Authorization: Bearer <token>"`,
    ]);
    expect(wrapper.find(".doc").attributes("href")).toBe("/documentation/getting-started/ai-assistants/");
  });

  test("the toggle switches to the ChatGPT steps and back", async () => {
    const wrapper = mountCard({ oauthAvailable: true });
    const toggle = wrapper.findAll(".sp-assistant__picker .v-btn");
    expect(toggle.map(button => button.text())).toEqual(["Claude", "ChatGPT"]);

    await toggle[1]!.trigger("click");
    expect(wrapper.find("#assistant-chatgpt").exists()).toBe(true);
    expect(wrapper.text()).toContain("Add custom MCP server");
    expect(wrapper.find("#assistant-claude-ai").exists()).toBe(false);
    expect(wrapper.find("#assistant-claude-code").exists()).toBe(false);
    expect(copied(wrapper)).toEqual([URL]);

    await toggle[0]!.trigger("click");
    expect(wrapper.find("#assistant-claude-ai").exists()).toBe(true);
    expect(wrapper.find("#assistant-chatgpt").exists()).toBe(false);
  });

  test("without OAuth, warns about BASE_URL and offers API tokens only", () => {
    const wrapper = mountCard({ url: "http://192.168.1.10:9925/mcp", oauthAvailable: false });
    const text = wrapper.text();

    expect(text).toContain("claude.ai, ChatGPT and the Claude apps can't connect until an admin sets BASE_URL to an HTTPS address with no sub-path. API tokens still work.");
    expect(text).toContain("with an API token in place of <token>");
    expect(text).not.toContain("Add custom connector");
    expect(text).not.toContain("Choose Connect");
    expect(text).not.toContain("Add custom MCP server");
    expect(wrapper.find("#assistant-claude-ai").exists()).toBe(false);
    expect(wrapper.find("#assistant-chatgpt").exists()).toBe(false);
    expect(wrapper.find(".sp-assistant__picker").exists()).toBe(false);
    expect(copied(wrapper)).toEqual([
      "http://192.168.1.10:9925/mcp",
      "claude mcp add --transport http spork http://192.168.1.10:9925/mcp --header \"Authorization: Bearer <token>\"",
    ]);
  });

  test("without a server-built URL, uses the address the browser reached Spork at", () => {
    const wrapper = mountCard({ url: null, oauthAvailable: false });
    const url = `${window.location.origin}/mcp`;

    expect(wrapper.text()).toContain(url);
    expect(copied(wrapper)).toEqual([
      url,
      `claude mcp add --transport http spork ${url} --header "Authorization: Bearer <token>"`,
    ]);
  });

  test.each(["/spork", "/spork/"])("without a server-built URL, keeps the sub-path %s", (path) => {
    subPath = path;
    const wrapper = mountCard({ url: null, oauthAvailable: false });
    const url = `${window.location.origin}/spork/mcp`;

    expect(wrapper.text()).toContain(url);
    expect(copied(wrapper)[0]).toBe(url);
  });

  test("points to API tokens for advanced users and to user settings otherwise", () => {
    const advanced = mountCard({ oauthAvailable: true, advanced: true });
    expect(advanced.text()).toContain("Create a token on the API Tokens page.");
    expect(advanced.text()).toContain("Manage Your API Tokens");

    const basic = mountCard({ oauthAvailable: true });
    expect(basic.text()).toContain("turn on Show advanced features");
    expect(basic.text()).not.toContain("Manage Your API Tokens");
    expect(basic.text()).toContain("User Settings");
  });
});
