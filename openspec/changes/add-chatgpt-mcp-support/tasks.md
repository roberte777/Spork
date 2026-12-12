# Tasks

## 1. Discovery

- [x] 1.1 Serve the protected resource metadata at `/.well-known/oauth-protected-resource` too, and verify with an integration test that both paths return the same JSON and 404 when OAuth is unavailable
- [x] 1.2 Add a JSON 404 for any other `/.well-known/` path, registered before the SPA, and verify `/.well-known/openid-configuration` returns 404 JSON with OAuth available and unavailable while the real metadata still returns 200

## 2. RFC 9207 issuer

- [x] 2.1 Serve the authorization server metadata with `authorization_response_iss_parameter_supported: true` and verify it in `test_authorization_server_metadata`
- [x] 2.2 Add `iss` to the allow and deny redirects in `OAuthService.decide` and verify with flow tests that it equals the metadata `issuer`
- [x] 2.3 Verify a client registered with `https://chatgpt.com/connector_platform_oauth_redirect` completes the code flow, with an integration test

## 3. Card and docs

- [x] 3.1 Add a ChatGPT section to `UserProfileAssistantCard.vue`, behind a Claude or ChatGPT toggle, with `en-US` strings, name ChatGPT in the OAuth-unavailable warning and the card description, and verify with `just ui-check` and a look at the card on desktop and phone widths
- [x] 3.2 Add ChatGPT steps to `docs/docs/documentation/getting-started/ai-assistants.md` and verify the page builds with `just docs`

## 4. Integration

- [x] 4.1 Run `just py-check` and `just ui-check` and verify both pass

## Workflow follow-up

- Archive after the stack below this branch, which archives `add-mcp-server`, merges.
