# Proposal

## Why

Users want to connect Spork to ChatGPT as well as Claude. ChatGPT looks for the MCP server's protected resource metadata at the bare `/.well-known/oauth-protected-resource`, which Spork doesn't serve: in production the SPA answers it, and `/.well-known/openid-configuration`, with its HTML page and a 200, so ChatGPT can't discover how to sign in. Users also have no instructions for ChatGPT.

## What Changes

- Serve the `/mcp` protected resource metadata at `/.well-known/oauth-protected-resource` as well as `/.well-known/oauth-protected-resource/mcp`.
- Answer 404 with JSON, never the SPA page, for any other `/.well-known/` path, such as `openid-configuration`, whether or not OAuth is available, so discovery falls back to the documents Spork does serve.
- Add the issuer as `iss` to the authorization response on allow and on deny (RFC 9207), and advertise `authorization_response_iss_parameter_supported`. With it, ChatGPT uses its stable redirect URI, `https://chatgpt.com/connector_platform_oauth_redirect`, instead of one per connection.
- The **Connect an AI Assistant** card gets a Claude or ChatGPT toggle that switches its instructions. The AI assistants docs page gains ChatGPT steps, and the OAuth-unavailable warning names ChatGPT too.
- Out of scope:
  - Client ID Metadata Documents (CIMD); ChatGPT falls back to dynamic client registration, which Spork already supports.
  - The Apps SDK extras: `search`/`fetch` tools, per-tool `securitySchemes`, widgets.

## Capabilities

### New Capabilities

### Modified Capabilities
- `oauth-provider`: discovery at the bare protected resource path, JSON 404s for other well-known paths, and `iss` on authorization responses.
- `mcp-server`: the Connect an AI Assistant card and the docs page cover ChatGPT.

## Impact

- Backend: `spork/mcp_server/oauth/routes.py` (metadata and well-known routes), `spork/mcp_server/oauth/service.py` (`iss` on redirects).
- Frontend: `UserProfileAssistantCard.vue` and `en-US.json` strings.
- Docs: `docs/docs/documentation/getting-started/ai-assistants.md`.
- Both capabilities are introduced by the in-flight `add-mcp-server` change, which must be archived before this one.
- No schema, migration or dependency changes.
