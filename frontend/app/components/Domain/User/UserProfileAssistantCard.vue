<template>
  <div class="sp-paper sp-assistant">
    <p class="sp-assistant__label">
      {{ $t('mcp.server-url') }}
    </p>
    <div class="sp-assistant__code sp-inset">
      <code class="sp-assistant__url">{{ serverUrl }}</code>
      <AppButtonCopy
        :copy-text="serverUrl"
        btn-class="sp-assistant__copy"
      />
    </div>

    <v-alert
      v-if="!oauthAvailable"
      type="warning"
      class="sp-assistant__warning"
      :icon="$globals.icons.alert"
    >
      <i18n-t
        keypath="mcp.oauth-unavailable"
        tag="span"
        scope="global"
      >
        <template #setting>
          <code>BASE_URL</code>
        </template>
      </i18n-t>
    </v-alert>

    <v-btn-toggle
      v-if="oauthAvailable"
      v-model="assistant"
      mandatory
      class="sp-assistant__picker"
      :aria-label="$t('mcp.choose-assistant')"
    >
      <v-btn value="claude">
        {{ $t('mcp.claude-title') }}
      </v-btn>
      <v-btn value="chatgpt">
        {{ $t('mcp.chatgpt-title') }}
      </v-btn>
    </v-btn-toggle>

    <div class="sp-assistant__clients">
      <section
        v-if="oauthAvailable && assistant === 'claude'"
        class="sp-assistant__client"
        aria-labelledby="assistant-claude-ai"
      >
        <h3
          id="assistant-claude-ai"
          class="sp-assistant__client-title"
        >
          {{ $t('mcp.claude-ai-title') }}
        </h3>
        <ol class="sp-assistant__steps">
          <li>{{ $t('mcp.claude-ai-step-1') }}</li>
          <li>{{ $t('mcp.claude-ai-step-2') }}</li>
          <li>{{ $t('mcp.claude-ai-step-3') }}</li>
        </ol>
        <p class="sp-assistant__note">
          {{ $t('mcp.claude-ai-apps') }}
        </p>
      </section>

      <section
        v-if="oauthAvailable && assistant === 'chatgpt'"
        class="sp-assistant__client sp-assistant__client--wide"
        aria-labelledby="assistant-chatgpt"
      >
        <h3
          id="assistant-chatgpt"
          class="sp-assistant__client-title"
        >
          {{ $t('mcp.chatgpt-title') }}
        </h3>
        <ol class="sp-assistant__steps">
          <li>{{ $t('mcp.chatgpt-step-1') }}</li>
          <li>{{ $t('mcp.chatgpt-step-2') }}</li>
          <li>{{ $t('mcp.chatgpt-step-3') }}</li>
        </ol>
        <p class="sp-assistant__note">
          {{ $t('mcp.chatgpt-note') }}
        </p>
      </section>

      <section
        v-if="!oauthAvailable || assistant === 'claude'"
        class="sp-assistant__client"
        aria-labelledby="assistant-claude-code"
      >
        <h3
          id="assistant-claude-code"
          class="sp-assistant__client-title"
        >
          {{ $t('mcp.claude-code-title') }}
        </h3>
        <template v-if="oauthAvailable">
          <p class="sp-assistant__text">
            <i18n-t
              keypath="mcp.claude-code-run"
              tag="span"
              scope="global"
            >
              <template #command>
                <code>/mcp</code>
              </template>
            </i18n-t>
          </p>
          <div class="sp-assistant__code sp-inset">
            <code class="sp-assistant__command"><template
              v-for="(word, i) in words(oauthCommand)"
              :key="i"
            >{{ i > 0 ? " " : "" }}<span :class="{ 'sp-assistant__word': !word.includes('://') }">{{ word }}</span></template></code>
            <AppButtonCopy
              :copy-text="oauthCommand"
              btn-class="sp-assistant__copy"
            />
          </div>
        </template>
        <p class="sp-assistant__text">
          <i18n-t
            :keypath="oauthAvailable ? 'mcp.claude-code-token' : 'mcp.claude-code-token-only'"
            tag="span"
            scope="global"
          >
            <template #token>
              <code>&lt;token&gt;</code>
            </template>
          </i18n-t>
        </p>
        <div class="sp-assistant__code sp-inset">
          <code class="sp-assistant__command"><template
            v-for="(word, i) in words(tokenCommand)"
            :key="i"
          >{{ i > 0 ? " " : "" }}<span :class="{ 'sp-assistant__word': !word.includes('://') }">{{ word }}</span></template></code>
          <AppButtonCopy
            :copy-text="tokenCommand"
            btn-class="sp-assistant__copy"
          />
        </div>
        <p class="sp-assistant__note">
          {{ advanced ? $t('mcp.create-a-token') : $t('mcp.turn-on-advanced') }}
        </p>
      </section>
    </div>

    <div class="sp-assistant__links">
      <v-btn
        variant="text"
        color="primary"
        :prepend-icon="$globals.icons.robot"
        to="/user/profile/connected-apps"
      >
        {{ $t('oauth.manage-connected-apps') }}
      </v-btn>
      <v-btn
        v-if="advanced"
        variant="text"
        color="primary"
        :prepend-icon="$globals.icons.api"
        to="/user/profile/api-tokens"
      >
        {{ $t('profile.manage-your-api-tokens') }}
      </v-btn>
      <v-btn
        v-else
        variant="text"
        color="primary"
        :prepend-icon="$globals.icons.user"
        to="/user/profile/edit"
      >
        {{ $t('profile.user-settings') }}
      </v-btn>
      <DocLink link="/documentation/getting-started/ai-assistants/" />
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * How to point an AI assistant at Spork's MCP server: the server URL with a copy button, and short
 * steps for Claude (claude.ai and Claude Code) or ChatGPT, picked with a toggle. Without OAuth, only
 * API tokens work, so the card says so and shows only Claude Code: claude.ai and ChatGPT can only
 * sign in with OAuth.
 */
const props = defineProps<{
  /** The MCP server's address, or null to use `/mcp` under the address the browser reached Spork at */
  url: string | null;
  /** Whether clients can sign in with OAuth; without it only API tokens work */
  oauthAvailable: boolean;
  /** Whether the user sees advanced features, which include the API tokens page */
  advanced: boolean;
}>();

/**
 * Without a BASE_URL the server can't know its own address, but the browser can: it reached Spork
 * at it, and the MCP server is at `/mcp` under the same origin and sub-path.
 */
const subPath = useRuntimeConfig().public.SUB_PATH.replace(/\/+$/, "");
const serverUrl = computed(() => props.url ?? `${window.location.origin}${subPath}/mcp`);

type Assistant = "claude" | "chatgpt";
const assistant = ref<Assistant>("claude");

const oauthCommand = computed(() => `claude mcp add --transport http spork ${serverUrl.value}`);
const tokenCommand = computed(() => `${oauthCommand.value} --header "Authorization: Bearer <token>"`);

/**
 * A command's words, so each can be kept whole when the command wraps: browsers otherwise break
 * `--header` after its dashes. URLs can still break anywhere, or they'd overflow on phones.
 */
function words(command: string) {
  return command.split(" ");
}
</script>

<style scoped>
.sp-assistant {
  padding: 20px 22px 14px;
}

.sp-assistant__label {
  font-weight: 800;
  font-size: 0.9375rem;
}

.sp-assistant__code {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
  padding: 4px 4px 4px 14px;
}

.sp-assistant__code code {
  flex: 1 1 auto;
  min-width: 0;
  padding: 8px 0;
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.875rem;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.sp-assistant__url {
  font-weight: 700;
}

.sp-assistant__word {
  white-space: nowrap;
}

.sp-assistant__code :deep(.sp-assistant__copy) {
  flex: none;
  align-self: flex-start;
  background: transparent;
}

.sp-assistant__warning {
  margin-top: 16px;
}

.sp-assistant__warning code,
.sp-assistant__text code {
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.875em;
  font-weight: 700;
}

.sp-assistant__picker {
  margin-top: 20px;
}

/* min-height, because the group sets each button's height inline */
.sp-assistant__picker > :deep(.v-btn) {
  min-height: 44px;
  min-width: 104px;
  font-size: 0.9375rem;
}

.sp-assistant__clients {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 20px 28px;
  margin-top: 20px;
}

.sp-assistant__client--wide {
  max-width: 64ch;
}

.sp-assistant__client {
  min-width: 0;
}

.sp-assistant__client-title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.1rem;
  line-height: 1.3;
}

.sp-assistant__steps {
  margin: 8px 0 0;
  padding-inline-start: 22px;
  font-size: 0.9375rem;
  line-height: 1.55;
}

.sp-assistant__steps li + li {
  margin-top: 4px;
}

.sp-assistant__text {
  margin-top: 8px;
  font-size: 0.9375rem;
  line-height: 1.55;
}

.sp-assistant__text + .sp-assistant__code {
  margin-top: 6px;
}

.sp-assistant__code + .sp-assistant__text {
  margin-top: 14px;
}

.sp-assistant__note {
  margin-top: 10px;
  font-size: 0.875rem;
  line-height: 1.5;
  color: var(--sp-ink-muted);
}

.sp-assistant__links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  margin: 18px -8px 0;
  padding-top: 10px;
  border-top: 1px solid var(--sp-line);
}

.sp-assistant__links :deep(.v-btn) {
  min-height: 44px;
}

.sp-assistant__links :deep(.sp-doclink) {
  margin-inline-start: 0;
}

@media (max-width: 599.98px) {
  .sp-assistant {
    padding: 16px 14px 10px;
  }

  .sp-assistant__clients {
    grid-template-columns: 1fr;
  }
}
</style>
