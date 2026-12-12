# Tasks

Groups 1–4 land on branch `-1`, groups 5–6 on `-2`, groups 7–9 on `-3`, and group 10 on `-4` (design.md Decision 15). Each branch ends with `just py-check` and `just ui-check` passing.

## 1. OAuth data model

- [x] 1.1 Add SQLAlchemy models for `oauth_clients`, `oauth_grants`, `oauth_authorization_codes`, `oauth_refresh_tokens` and `oauth_access_tokens` in `spork/db/models/users/oauth.py`, with the cascades from design.md Decision 5. Verify the models import and `just py-mypy` passes.
- [x] 1.2 Generate the Alembic migration with `just py-migrate "add oauth tables"`. Verify upgrade and downgrade on SQLite (`just py-test`) and PostgreSQL (`just py-postgres` startup, then the migration test suite with Postgres).
- [x] 1.3 Add repositories for the five tables to `AllRepositories`, plus hashing helpers (SHA-256 of prefixed `token_urlsafe(32)` tokens). Verify with unit tests that only hashes are stored and a raw token round-trips by hash.

## 2. OAuth provider and endpoints

- [x] 2.1 Add the `mcp>=2.3,<2.4` dependency with `uv add`. Verify `uv run python -c "import mcp.server.auth.routes"` succeeds.
- [x] 2.2 Implement `spork/mcp_server/oauth/availability.py` (`oauth_available()` per design.md Decision 3). Verify unit tests cover the default URL, `http` on a LAN IP, `https`, and `http://localhost:9000`.
- [x] 2.3 Implement the Spork-backed `OAuthAuthorizationServerProvider` in `spork/mcp_server/oauth/provider.py`:
  - client registration and lookup
  - `authorize` returning the consent URL with a signed 10-minute request JWT
  - code load and exchange (single use)
  - refresh exchange with rotation and 90-day idle expiry
  - access token load with a 1-hour expiry
  - revocation, with refresh revocation cascading to its access tokens

  Verify with unit tests for each spec scenario under "Authorization codes are single-use and short-lived", "Token lifetimes and refresh rotation", and "Token revocation endpoint".
- [x] 2.4 Register the SDK auth routes and the protected resource metadata route in `spork/app.py` before `mount_spa`, only when `oauth_available()`. Verify integration tests for:
  - both metadata documents, with issuer and endpoints under `BASE_URL`
  - 404s when OAuth is unavailable
  - `GET /register` still serving the SPA page while `POST /register` registers a client
- [x] 2.5 Add `/api/oauth/requests/{request}`, with GET for the request details and POST for the approve or deny decision returning the redirect URL, using normal session auth. Verify integration tests for allow (code and state), deny (`access_denied` and state), an expired request JWT, and a tampered request JWT.
- [x] 2.6 Verify end to end in an integration test: register, then authorize, then approve via `/api/oauth/requests`, then exchange the code with a PKCE verifier, then refresh. Include the missing-challenge and unregistered-redirect-URI rejections.

- [x] 2.7 Harden registration and the approval page: refuse unsafe redirect URIs at registration and on every request, cap registration sizes, limit registrations per address and in total, detect refresh token reuse, and keep the approval page out of frames. Verify unit tests for each "Registration is limited" scenario, the reuse scenarios, the SPA framing headers, and Vitest tests that the page never navigates to a script URL or offers choices inside a frame.

## 3. Connected apps, cleanup and password change

- [x] 3.1 Add `GET /api/oauth/connections` (the current user's grants, with client name, `approved_at` and `last_used_at`) and `DELETE /api/oauth/connections/{id}` (deletes the grant and its tokens), with `*Out` schemas, then run `just generate`. Verify integration tests show users only see and revoke their own grants, and that a revoked client's access token then fails.
- [x] 3.2 Throttle `last_used_at` updates on token use to once a minute per grant. Verify with a unit test using a frozen clock.
- [x] 3.3 Add the daily `purge_oauth_records` scheduler task (design.md Decision 13) and register it in `spork/app.py`. Verify unit tests show an unapproved 25-hour-old client is deleted, an approved one is kept, and expired codes, tokens and 90-day-idle refresh tokens are purged.
- [x] 3.4 On password change (where `tokens_valid_after` is set in `spork/db/models/users/users.py`), delete the user's OAuth access and refresh tokens but keep the grants. Verify with an integration test that a password change makes the client's access and refresh tokens fail.

## 4. Consent and Connected apps UI

- [x] 4.1 Add the API client `frontend/app/lib/api/user/oauth.ts` for requests and connections. Verify with `just ui-check` type checking.
- [ ] 4.2 Add `frontend/app/pages/oauth/consent.vue` with `auth` middleware. It shows the client name and redirect host with Allow and Deny, and redirects with `window.location`. Follow `frontend/DESIGN.md`. Verify with a Vitest component test, and manually (frontend-e2e skill) for a signed-out password login and an OIDC login that both return to the consent page.
- [x] 4.3 Add `frontend/app/pages/user/profile/connected-apps.vue` (list, last used, Revoke with confirm) and link it from the profile hub. Verify with a Vitest test and a phone-width and dark-mode check via the frontend-e2e skill.
- [x] 4.4 Add every new string to `frontend/app/lang/messages/en-US.json`. Verify there are no hardcoded UI strings in the new pages (`just ui-check` lint).

## 5. MCP server mount and auth

- [x] 5.1 Create `spork/mcp_server/server.py` building `MCPServer(stateless_http=True, json_response=True)`, with the provider when `oauth_available()` and otherwise a `TokenVerifier` that accepts API tokens only. Mount it at `/mcp` before `mount_spa`, and run its session manager inside `lifespan_fn`. Verify an integration test can `initialize` over `/mcp` with the API test client.
- [x] 5.2 Make `load_access_token` and the API-token verifier fall back to the existing `long_token` JWT check (`validate_long_live_token`), returning an `AccessToken` that carries `user_id` and `client_label`. Verify integration tests from spec "MCP authentication": an API token works, an OAuth token works, no token gives 401 with `WWW-Authenticate`, a cookie-only request gives 401, and a deleted API token gives 401.
- [x] 5.3 Implement `spork/mcp_server/context.py`: read the token, run the body in `anyio.to_thread.run_sync`, open `session_context()`, load the user with `admin=False`, and build scoped `AllRepositories` and services. Add one error boundary that turns `NoEntryFound`, permission and validation errors into tool errors. Verify with unit tests for each error mapping and for removing admin powers.
- [x] 5.4 Add `spork/mcp_server/schemas.py` with shared result models (summary with `url`, the pagination envelope), outside `spork/schema/`. Verify `just generate` produces no TypeScript changes for them.

## 6. Read-only tools

- [x] 6.1 Implement `search_recipes` and `get_recipe` in `spork/mcp_server/tools/recipes.py`, reusing `group_recipes.page_all` filters and `RecipeService.get_one`. Verify integration tests for the "Recipe search" and "Recipe read" scenarios and for the not-found and other-group errors.
- [x] 6.2 Implement `list_tags`, `list_categories`, `list_tools`, `list_cookbooks`, `search_foods` and `search_units` in `spork/mcp_server/tools/organizers.py`. Verify integration tests, including "garlic" ranking before "garlic powder".
- [x] 6.3 Implement `get_meal_plan` in `spork/mcp_server/tools/meal_plans.py`. Verify an integration test that a date range returns only entries in range, ordered by date and position.
- [x] 6.4 Implement `list_shopping_lists` and `get_shopping_list` in `spork/mcp_server/tools/shopping_lists.py`. Verify an integration test that items return with checked state and labels, and that another household's list is not found.
- [x] 6.5 Verify with an integration test that `tools/list` returns exactly the tools registered so far with descriptions and input schemas. This test grows to the full 25 in group 9.
- [ ] 6.6 Manually connect Claude Code with an API token (`claude mcp add --transport http …`) and a claude.ai custom connector against a test deployment with an HTTPS `BASE_URL`. Verify both can search recipes and read a meal plan.

## 7. Service refactors

- [x] 7.1 Move setting a recipe image from a URL from `POST /api/recipes/{slug}/image` into `RecipeService.set_image_from_url`, and make the route call it. Verify the existing route tests pass unchanged.
- [x] 7.2 Move scraper-context application on URL import into `RecipeService.create_from_url`, and make the route call it. Verify the existing scraper and route tests pass unchanged.
- [x] 7.3 Extract recipe and shopping list event publishing into a helper that works with or without `BackgroundTasks`, and switch the routes to it. Verify the existing event and webhook tests pass unchanged.
- [x] 7.4 Expose the organizer name resolver (`_resolve_organizer`) as a public repository method. Verify unit tests for case-insensitive matching and for creating a missing organizer.

## 8. Ingredient resolution

- [x] 8.1 Implement `spork/mcp_server/ingredients.py` on top of `DataMatcher`:
  - exact matching only, with the fuzzy match leading the suggestions
  - up to five suggestions at cutoff 60
  - `new_foods`/`new_units` creation only for listed names with no existing match
  - creation turned off for shopping list items
  - all names resolved before any write

  Verify unit tests for each scenario under "Food and unit matching", "Unmatched names block the write", and "Explicit creation of foods and units".
- [x] 8.2 Add the structured ingredient input model: `{quantity, unit, food, note}` with at least one field set, or `{title}`. Plain strings are rejected. Verify unit tests that a plain string fails validation and that a section title round-trips.

## 9. Write tools and attribution

- [x] 9.1 Implement `create_recipe` and `update_recipe` using the ingredient resolver, organizer resolution, household defaults, and `patch_one` semantics, where a list that is sent replaces the existing list. Verify integration tests for every "Recipe creation", "Structured ingredients only", "Organizers by name" and "Recipe update" scenario, and for the locked-recipe permission error.
- [x] 9.2 Implement `delete_recipe` with the `confirm` requirement. Verify integration tests for missing `confirm`, owner delete, and an admin refused on someone else's recipe.
- [x] 9.3 Implement `import_recipe_from_url` and `set_recipe_image_from_url` on the refactored service methods. Verify integration tests with the scraper's existing HTML fixtures for success, no recipe found, and a non-image URL.
- [x] 9.4 Add timeline attribution (`recipe.created-via-client` and `recipe.updated-via-client` in `spork/lang/messages/en-US.json`) for create, update and import. Verify integration tests for an OAuth client name and an API token name.
- [x] 9.5 Implement `add_meal_plan_entry`, `update_meal_plan_entry` and `delete_meal_plan_entry` (with `confirm`). Verify integration tests for a recipe entry, a free-text "Leftovers" entry, moving an entry, and a recipe from another group.
- [x] 9.6 Implement `add_shopping_list_items`, `add_recipe_to_shopping_list` (with `scale`), `check_shopping_list_items`, `remove_shopping_list_items` and `delete_shopping_list` (both with `confirm`). Verify integration tests for a free-text item, an unknown food rejected with suggestions, the doubled-rice scaling scenario, checking items, and removing items.
- [x] 9.7 Verify with the `tools/list` integration test that exactly the 25 tools in spec "Tool catalog" are exposed, and that every destructive tool's description tells the model to get the user's approval.
- [x] 9.9 Edit recipes by id against a version (design.md Decision 10b): `get_recipe` returns ids and a version; `update_recipe` requires the version and takes update, add, remove and order per list, and add and remove for organizers; nutrition merges; a failed write deletes the organizers it created; URLs Spork can't fetch get a clear error. Verify integration tests for each "Recipe update", "Recipe update checks the version" and "Recipe lists are edited by id" scenario.
- [x] 9.10 Make `search_foods` and `search_units` batch searches with an exact flag per name, matching names the way writes link them; let `new_foods` name a shopping list label; add `list_labels`. Verify integration tests for many names in one call, exact and inexact matches, two rows sharing a normalized name, a new food's label, and listing labels.
- [ ] 9.8 Manually, through a claude.ai connector, create a recipe that needs one new food, add it to a meal plan, add it to a shopping list doubled, and delete a test recipe after confirmation. Verify the recipe's timeline names the client.

## 10. Settings card and docs

- [x] 10.1 Add `mcp_url` and `mcp_oauth_available` to `AppInfo` (`spork/schema/admin/about.py`) and `GET /api/app/about`, then run `just generate`. Verify an integration test for both values with a default `BASE_URL` and with an HTTPS `BASE_URL`.
- [x] 10.2 Add the **Connect an AI assistant** card to `frontend/app/pages/user/profile/index.vue` for every user. It shows the URL, a copy button, and claude.ai and Claude Code instructions, plus the `BASE_URL` warning when OAuth is unavailable. Follow `frontend/DESIGN.md` and add `en-US` strings. Verify with a Vitest test for both states and a phone-width and dark-mode check.
- [x] 10.3 Add `docs/docs/documentation/getting-started/ai-assistants.md`:
  - connecting claude.ai, the Claude apps and Claude Code
  - the tool list and limits
  - food creation and delete confirmation
  - revoking access
  - the HTTPS and root-path requirement for OAuth

  Add it to `docs/mkdocs.yml` and link it from `api-usage.md`. Verify with `just docs` that the page builds and the link resolves.

## Workflow follow-up

- Open each stacked branch's PR with the `open-pr` skill as it becomes code complete (`-1` through `-4`).
- Archive the change with `/openspec-archive-change` after `-4` merges.
