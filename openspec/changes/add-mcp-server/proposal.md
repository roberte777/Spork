# Proposal

## Why

Spork users already ask AI assistants to plan meals, write recipes, and build shopping lists, then copy the results into Spork by hand. A built-in MCP server lets an assistant (claude.ai on the web or phone, Claude Desktop, Claude Code) read and change the user's recipes, meal plans, and shopping lists directly, with the same permissions the user has in the UI.

## What Changes

- Add an **MCP endpoint** at `/mcp`, built into the existing FastAPI app using the official `mcp` Python SDK. It uses streamable HTTP in stateless mode and is always on, with no setting to enable it.
- Make Spork an **OAuth 2.1 authorization server** for that endpoint. This is what lets claude.ai and the Claude phone app connect.
  - Open dynamic client registration, PKCE, and a single scope that grants what the user can do.
  - A new approval page in the frontend. It reuses the normal login, so password and OIDC sign-in both work.
  - Access tokens last 1 hour. Refresh tokens rotate and expire after 90 days without use.
  - Client registrations that no user approves are deleted after 24 hours.
  - The issuer is `BASE_URL`. OAuth is unavailable while `BASE_URL` is the default or not HTTPS (localhost excepted).
- `/mcp` also accepts existing **long-lived API tokens** as `Authorization: Bearer`, for clients like Claude Code.
- Add **24 task-shaped tools**, each acting as the signed-in user inside that user's own group and household, with no admin powers:
  - **Recipes:** search, get, create, update, delete, import from a URL, set the image from a URL.
  - **Organizers:** list tags, categories, tools and cookbooks; search foods and units.
  - **Meal plans:** read a date range; add, update and delete entries (recipe or free text, with an entry type).
  - **Shopping lists:** list, read, add items, add a recipe's ingredients with a scale, check items, remove items, delete a list.
- **Recipe authoring** takes structured ingredients only (`quantity`, `unit`, `food`, `note`, or a section title), with no free-text parser fallback.
  - Every food and unit name is matched against the database.
  - An unmatched name rejects the whole call and returns the closest existing matches.
  - A food or unit is created only when the call lists it in `new_foods` or `new_units`, and a new name that matches an existing one exactly is still rejected. A name that only resembles one is neither linked nor rejected.
  - Tags, categories and tools are referred to by name, matched without regard to case, and created when missing.
- Destructive tools (deleting a recipe, a meal plan entry, shopping list items or a list) refuse to run unless called with `confirm: true`.
- A recipe created or updated through MCP gets a timeline event naming the client (the OAuth client name or the API token name).
- Tool results are compact JSON (`structuredContent`). Search and list tools return summaries and paginate.
- **User settings:**
  - A **Connect an AI assistant** card with the `/mcp` URL, a copy button, and short instructions for claude.ai and Claude Code. It warns when OAuth is unavailable because of `BASE_URL`.
  - A **Connected apps** list showing each approved client and when it was last used, with a **Revoke** button.
- A **docs page** describing how to connect and what the MCP can and can't do.
- Some logic that only exists in route handlers today moves into services so the routes and the MCP tools share it: setting a recipe image from a URL, applying scraper context on URL import, and publishing recipe and shopping list events.
- Out of scope:
  - Admin, user, group and household management; webhooks; settings; comments and ratings.
  - Random meal suggestions from meal plan rules.
  - Uploading image bytes through MCP.
  - Changes to the ingredient parsers.
  - Split OAuth scopes (such as read-only).

## Capabilities

### New Capabilities

- `oauth-provider`: Spork as an OAuth 2.1 authorization server for its MCP endpoint, covering discovery metadata, dynamic client registration, the approval flow, token issuance, refresh, revocation, the Connected apps list, and cleanup of unapproved clients.
- `mcp-server`: the `/mcp` endpoint and its tools, covering authentication (OAuth access tokens and API tokens), user scoping, the recipe, organizer, meal plan and shopping list tools, ingredient matching rules, confirmation of destructive calls, timeline attribution, result format, and the settings card and docs that explain how to connect.

### Modified Capabilities

None. `openspec/specs/` has no capabilities yet.

## Impact

- **Database:** new tables for OAuth clients, authorization codes, access tokens and refresh tokens, with foreign keys to users. Needs an Alembic migration tested on SQLite and PostgreSQL.
- **Backend:**
  - A new `spork/mcp_server/` package containing the MCP server, its tools, and a Spork-backed implementation of the SDK's OAuth provider interface.
  - The SDK's auth routes (`/.well-known/*`, `/authorize`, `/token`, `/register`, `/revoke`) and `/mcp` are mounted in `spork/app.py` before the SPA catch-all.
  - New `/api/oauth/*` endpoints for the approval page and the Connected apps list.
  - A new daily scheduler task to delete unapproved clients.
  - Route-only logic moves into `RecipeService` and `ShoppingListService`.
- **Frontend:**
  - A new approval page.
  - A **Connect an AI assistant** card and a Connected apps page under `/user/profile`.
  - A new API client.
  - New `en-US` strings.
  - TypeScript types regenerated with `just generate`.
- **Docs:** a new page under `docs/docs/documentation/`, linked from the API usage page.
- **Dependencies:** adds `mcp` (official Python SDK, 2.x).
