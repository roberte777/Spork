import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { createI18n } from "vue-i18n";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import messages from "@/lang/messages/en-US.json";
import UserProfileAssistantCard from "./UserProfileAssistantCard.vue";

const URL = "https://spork.example.com/mcp";

function mountCard(props: { url?: string; oauthAvailable: boolean; advanced?: boolean }) {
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
  test("with OAuth, shows the URL and how to add it to claude.ai and Claude Code", () => {
    const wrapper = mountCard({ oauthAvailable: true });
    const text = wrapper.text();

    expect(text).toContain(URL);
    expect(text).toContain("Add custom connector");
    expect(text).toContain("Claude Code");
    expect(text).not.toContain("can't connect");

    expect(copied(wrapper)).toEqual([
      URL,
      `claude mcp add --transport http spork ${URL}`,
      `claude mcp add --transport http spork ${URL} --header "Authorization: Bearer <token>"`,
    ]);
    expect(wrapper.find(".doc").attributes("href")).toBe("/documentation/getting-started/ai-assistants/");
  });

  test("without OAuth, warns about BASE_URL and offers API tokens only", () => {
    const wrapper = mountCard({ url: "http://localhost:8080/mcp", oauthAvailable: false });
    const text = wrapper.text();

    expect(text).toContain("claude.ai and the Claude apps can't connect until an admin sets BASE_URL to an HTTPS address. API tokens still work.");
    expect(text).toContain("with an API token in place of <token>");
    expect(copied(wrapper)).toEqual([
      "http://localhost:8080/mcp",
      "claude mcp add --transport http spork http://localhost:8080/mcp --header \"Authorization: Bearer <token>\"",
    ]);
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
