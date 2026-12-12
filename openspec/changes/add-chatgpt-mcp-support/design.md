# Design

## Context

The OAuth endpoints come from the `mcp` SDK (`create_auth_routes`, `create_protected_resource_routes`) and are registered at the app root before the SPA mount, whose catch-all answers any unmatched GET with its page and a 200. The SDK serves protected resource metadata only at the path-suffixed URL its 401 `WWW-Authenticate` header names, and builds the authorization server metadata itself, without the RFC 9207 field. The approval page's allow and deny redirects are built in `OAuthService.decide`.

## Goals / Non-Goals

**Goals:**
- Every discovery URL ChatGPT tries gets JSON or a JSON 404, never HTML.
- ChatGPT gets its stable redirect URI.

**Non-Goals:**
- `iss` on the SDK's own error redirects from `/authorize` (bad scope, unknown client). ChatGPT treats those as failures either way.
- CIMD; the SDK doesn't support it on the server side.

## Decisions

- **Bare PRM path is a second route with the same handler.** Built from the same `ProtectedResourceMetadata` the SDK route serves, so the two can't drift. Alternative: redirecting the bare path to the suffixed one; some clients don't follow redirects on discovery.
- **One `/.well-known/{path:path}` 404 route, registered after the OAuth routes and before the SPA.** Starlette matches in order, so the real metadata routes still win. It's registered in both the available and unavailable cases, replacing the per-path well-known 404s. Alternative: listing `openid-configuration` alone; the next client to probe another path would hit the same HTML 200.
- **Replace the SDK's metadata route rather than wrap its response.** `build_metadata` is public; Spork builds the metadata with it, sets `authorization_response_iss_parameter_supported`, and serves it with the SDK's `MetadataHandler` and CORS wrapper. The `iss` value comes from the same issuer string the metadata serializes, so they match exactly, as RFC 9207 and ChatGPT require.
- **`iss` added in `OAuthService.decide`** next to `code`/`state` and `error`/`state`, using the existing `add_query_params`.

## Risks / Trade-offs

- [A client that checks `iss` against an issuer with a trailing slash] → The issuer, the PRM's `authorization_servers` and `iss` all come from one serialization; a test asserts they're equal.
- [ChatGPT's UI labels change] → The card and docs name only the menu path OpenAI documents; the docs link to OpenAI's guide.
- [Shared OpenAI egress addresses hit the 20 registrations an hour limit] → ChatGPT registers once per connection; acceptable for a self-hosted server.
