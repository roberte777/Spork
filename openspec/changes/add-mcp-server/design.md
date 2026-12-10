# Design

## Context

See proposal.md (Why) for motivation, and `specs/oauth-provider` and `specs/mcp-server` for the required behavior.

The current code shapes the approach in these ways:

- **Request auth** (`spork/core/dependencies/dependencies.py`):
  - A request is authenticated by a Bearer header or, failing that, the `spork.access_token` cookie, which holds an HS256 JWT signed with `settings.SECRET`.
  - Long-lived API tokens are JWTs with a `long_token` claim. The full JWT is stored in `long_live_tokens` and checked against that table on every request.
- **Login redirect:** browser login is password or OIDC. The SPA's `auth` middleware sends signed-out users to `/login?redirect=<path>`, and `login.vue` honors relative redirects, including across the OIDC round trip.
- **Routing:** in production, `spa.mount_spa` mounts a catch-all `StaticFiles` at `/` last, so anything registered before it takes precedence. In dev, Nuxt only proxies `/api/**` to the backend.
- **Domain logic lives in services**, but some of it is still in route handlers:
  - recipe event publishing
  - the scraper-context step of URL import
  - setting a recipe image from a URL
  - shopping list event publishing
- **Visibility:** recipes are visible group-wide through `group_recipes`. Meal plans and shopping lists are household-scoped repos.
- **SQLAlchemy is synchronous**, so services expect a `Session` from `generate_session` or `session_context()`.
- **The `mcp` SDK 2.x provides:**
  - `MCPServer` (formerly `FastMCP`), with a stateless streamable HTTP app
  - an `OAuthAuthorizationServerProvider` protocol plus `create_auth_routes` (`/.well-known/oauth-authorization-server`, `/authorize`, `/token`, `/register`, `/revoke`) and protected resource metadata routes
  - a `ProviderTokenVerifier` that calls `provider.load_access_token`

## Goals / Non-Goals

**Goals:**
- Reuse the SDK's protocol and OAuth handlers and implement only Spork's storage and approval step.
- Have MCP tools call the same services the REST routes use, so permissions and side effects (events, defaults, scaling, merging) match the UI.
- Keep the tool input and output models out of the generated TypeScript types.

**Non-Goals:**
- A general OAuth provider for third-party apps beyond MCP (no OpenID Connect, no client-credentials grant).
- Supporting Spork deployed under a URL sub-path for OAuth (see Risks).
- Making the services async.

## Decisions

### 1. Package layout

Everything new on the backend lives in `spork/mcp_server/`:

- **`server.py`:** builds the `MCPServer` and registers the tools.
- **`tools/`:** `recipes.py`, `organizers.py`, `meal_plans.py`, `shopping_lists.py`.
- **`schemas.py`:** Pydantic input and output models for the tools.
- **`context.py`:** turns the authenticated token into a user, repos and services.
- **`auth.py`:** the `SporkAccessToken` both token kinds become, the API-token check, and the API-token-only verifier.
- **`ingredients.py`:** food and unit matching, suggestions and creation rules.
- **`oauth/`:** `provider.py` (the SDK provider protocol), `availability.py` (the `BASE_URL` checks), and the `/api/oauth/*` controller.

The tool schemas stay out of `spork/schema/` so `just generate` doesn't export them to TypeScript. They describe tool I/O, not REST bodies.

*Alternative:* tools as thin wrappers over HTTP calls to `/api`. Rejected because it doubles the auth hops and loses typed service errors, and the choice to build the server in was already made.

### 2. Mounting in `spork/app.py`

- **The MCP app:** `MCPServer(..., stateless_http=True, json_response=True)`. Its streamable HTTP app is mounted at `/mcp` inside `api_routers()`, before `mount_spa`, so it comes before the SPA catch-all.
- **Lifespan:** the SDK's session manager must run for the app's whole lifetime, so `lifespan_fn` enters it after `start_scheduler()`.
- **Auth routes:** when OAuth is available (Decision 3), the SDK's auth routes and the protected resource metadata route are added at the root, also before the SPA.
- **The `/register` clash:** the SDK's route is `POST`-only. The SPA's `/register` page is a `GET` that Starlette still sends to the SPA mount, because a method mismatch is only a partial match. A test pins this.

*Alternative:* mount auth under `/api/oauth` with an issuer path. Rejected because RFC 8414 path-based discovery is less widely supported by MCP clients than root-level metadata.

### 3. OAuth availability

`oauth_available()` is true when `BASE_URL` is not the default and either uses `https` or has host `localhost` or `127.0.0.1`. The SDK's `validate_issuer_url` has the same rule.

- **When false:** the SDK server is built with a `TokenVerifier` that accepts only API tokens, and no auth routes are registered. The OAuth endpoints therefore return the SPA's 404, as the spec requires.
- **When true:** the server is built with the provider.
- The value is computed once at startup, because `BASE_URL` only changes on restart.
- `GET /api/app/about` gains `mcpUrl` and `mcpOauthAvailable` so the settings card can show the URL and the warning.

### 4. Token format and storage

All OAuth tokens and codes are opaque random strings, not JWTs:

- They come from `secrets.token_urlsafe(32)` with a type prefix (`spk_oat_`, `spk_ort_`, `spk_oac_`) so leaked tokens are easy to recognize.
- Only their SHA-256 hashes are stored.
- Every check already needs a database lookup (for revocation and last-used tracking), so a JWT would add nothing.

API tokens are left unchanged. `load_access_token` tries the OAuth token table first, then falls back to the existing `long_token` JWT check (`validate_long_live_token`). Both paths return an `AccessToken` subclass that carries `user_id` and a `client_label` (the OAuth client name or the API token name).

### 5. Data model

There are five new tables. A client is kept once any user approves it, and only never-approved clients are purged (Decision 13). The other four are deleted when their user or grant is deleted.

| Table | Columns | Notes |
|---|---|---|
| `oauth_clients` | `client_id` (PK, random), `client_secret_hash` (nullable), `client_name`, `redirect_uris` (JSON), `metadata` (JSON, the full registration), `approved_at` (first approval, nullable), `created_at` | Public clients (PKCE, no secret) are the norm. |
| `oauth_grants` | `id`, `user_id`, `client_id`, `approved_at`, `last_used_at`; unique on `(user_id, client_id)` | One row per approved user and client pair. This is the Connected apps list, and revoking deletes it. |
| `oauth_authorization_codes` | `code_hash`, `grant_id`, `redirect_uri`, `redirect_uri_provided_explicitly`, `code_challenge`, `scopes`, `expires_at` | Deleted on exchange, which makes codes single-use. |
| `oauth_refresh_tokens` | `token_hash`, `grant_id`, `last_used_at`, `created_at` | Deleted on rotation. |
| `oauth_access_tokens` | `token_hash`, `grant_id`, `refresh_token_id` (nullable, cascade), `expires_at` | Deleting a refresh token through revocation removes the access tokens issued from it. |

`last_used_at` on the grant is updated at most once a minute per grant, so the database isn't written on every tool call.

### 6. The approval step

The SDK's `/authorize` handler validates the client, the redirect URI and the PKCE parameters, then calls `provider.authorize(client, params)`:

1. **The provider** serializes the request (client id, redirect URI, challenge, state, scopes) into a short-lived JWT signed with `settings.SECRET`, valid for 10 minutes. It returns `{frontend}/oauth/consent?request=<jwt>`. `{frontend}` is `BASE_URL`, or `http://localhost:3000` in dev, built the same way `oidc_login_redirect_url` is.
2. **The consent page** is `frontend/app/pages/oauth/consent.vue`. It uses the `auth` middleware, so a signed-out user goes through `/login?redirect=/oauth/consent?request=…` and comes back after password or OIDC sign-in.
3. **The page loads the request:** `GET /api/oauth/requests/{jwt}` verifies the JWT and returns the client name and redirect host.
4. **The user decides:** **Allow** or **Deny** calls `POST /api/oauth/requests/{jwt}` with `{approve: bool}`. That endpoint uses the normal session auth. It creates or updates the grant, issues the code, and returns the redirect URL (`code` and `state`, or `error=access_denied`).
5. **The page redirects** the browser with `window.location`.

The page runs on Spork's origin and navigates to a URL a stranger registered, so the redirect URI rules matter. The SDK accepts any URL, including `javascript:`. Spork refuses those at registration, again when reading a request, and the page refuses them a third time before navigating. The page must also never load inside another site's frame, where that site could trick a click on Allow. The SPA serves `/oauth/*` with `frame-ancestors 'none'` and `X-Frame-Options: DENY`, and the page shows no choices when framed, which also covers the dev server.

*Alternative:* a server-rendered consent page. Rejected because it would need its own login handling, and OIDC only finishes inside the SPA.

*Alternative:* a database table for pending requests. Rejected because a signed JWT needs no cleanup and the request is useless without a signed-in user anyway.

### 7. Tool execution context

Each tool:

1. **Reads the token:** gets the `AccessToken` from the SDK's auth context.
2. **Runs the work in a thread:** the synchronous body runs via `anyio.to_thread.run_sync`, so database work doesn't block the event loop.
3. **Builds a scoped context:** inside that thread it opens `session_context()`, loads the user, and builds `AllRepositories(session, group_id=user.group_id, household_id=user.household_id)`.
4. **Calls a service.**

Admin-only powers are removed by building the services with a copy of the user that has `admin=False`, so `RecipeService.can_delete` and similar checks fall back to normal-user rules. The `can_*` flags (`can_manage`, `can_organize`, …) are left unchanged, because they are ordinary household permissions.

Service exceptions such as `NoEntryFound`, `PermissionDenied` and validation errors are caught at one boundary and turned into tool errors with readable messages.

### 8. Moving route-only logic into services

Logic the tools need but that only exists in route handlers moves into services, and the routes call the new methods:

- `RecipeService.set_image_from_url(slug, url)`, moved from `POST /{slug}/image`.
- `RecipeService.create_from_url(url, include_tags, include_categories)`, which runs the scraper, applies the scraper context, and calls `create_one`. The context step is its own method, `create_from_scraped`, which the route calls after running the scraper itself, so the route's scraper stays where its tests patch it.
- Recipe, meal plan and shopping list event publishing becomes small helpers in `spork/services/event_bus_service/publishers.py` that take a publish function, so routes (with `BackgroundTasks`) and tools (synchronous, `bg=None`) publish the same events.

REST behavior is unchanged, and the existing route tests guard the refactor.

### 9. Ingredient matching

`spork/mcp_server/ingredients.py` uses the existing `DataMatcher`'s index of the group's foods and units by normalized name, plural and alias (plus abbreviation for units):

- **Linking:** a name links only on an exact match against that index, after normalizing case, accents and punctuation. The parser's `rapidfuzz` fallback (`fuzz.ratio` at 85 for foods and 70 for units) doesn't link, because distinct foods can be close spellings: "pears" scores 88.9 against "peas".
- **Suggestions:** an unmatched name fails the call. Its suggestions lead with the parser's fuzzy match, if any, then `rapidfuzz.process.extract` over the same keys at a lower cutoff (60), up to 5 distinct foods or units.
- **Explicit creation:** a name in `new_foods` or `new_units` is refused only when it matches an existing food or unit exactly, and the error returns that match. A name that is only close to one, such as "pears" next to "peas", can be created.
- **Order of work:** the whole ingredient list is resolved before anything is written. Creation of new foods and units and the recipe write then happen in one session, so a failed recipe write can't leave orphan foods behind.
- **Shopping list items** use the same resolver with creation turned off.

### 10. Organizers by name on create

`RepositoryRecipes.update` already resolves organizer names case-insensitively and creates missing ones (`_resolve_organizer`), but create resolves by id only. The resolver becomes a public repository method, and the tool layer resolves tag, category and tool names to `*Out` objects before calling `create_one` or `patch_one`. The REST create path stays as it is.

### 10b. Editing by id, against a version

`update_recipe` used to take whole lists and guess which existing entry each sent entry stood for, so it could keep step links, timers and substitutions the tools can't carry. Every review found a new case the guess got wrong, and a wrong guess quietly damages a user's recipe: a link moves to the wrong step, a timer survives a rewrite, an omitted entry is deleted.

Now `get_recipe` gives each ingredient, step and note an id (`i1`, `s1`, `n1`) and the recipe a `version`, a hash of everything `update_recipe` can change. `update_recipe` requires that version, refuses the call when the recipe changed since, and takes changes per list: `update` by id (only the fields sent), `add` after an id, `remove` by id, and an optional full `order`. Tags, categories and tools are added and removed by name. An entry the call doesn't name is copied as it is, so nothing it can't see is lost, and leaving an entry out never deletes it.

The ids are positions because Spork gives steps new ids on every save. Positions are exact because the version check guarantees the call names the list it read. The version leaves out the rating and image, which `update_recipe` can't change, so a rating doesn't refuse an edit.

A step whose text changes while its timer doesn't keeps the timer, and the result carries a warning so the model can fix or mention it. Organizers and foods a failed write created are deleted again.

### 11. Attribution

After a successful MCP `create_recipe`, `update_recipe` or `import_recipe_from_url`, the tool adds a `RecipeTimelineEvent` with type `info` and a subject from new backend `en-US` strings (`recipe.created-via-client` and `recipe.updated-via-client`), with the user and the client label filled in. The subject is stored as rendered text, since the `<key>|<name>` form other `info` events use carries only one value. `RecipeService.create_one` already adds its own "recipe created" system event, and that stays.

### 12. Tool results and pagination

- **Outputs:** the tools return Pydantic models as `structuredContent`. Summaries include `id`, `slug`, `name` and `url`, built with the existing `spork/services/urls/url_constructors.py`.
- **Pagination:** list and search tools take `page` and `per_page` (default 20, max 100) and return `page`, `per_page`, `total` and `items`.
- **Descriptions:** each tool description says when to use it, and for destructive tools, that the user's approval is needed before passing `confirm: true`.

### 13. Cleanup and password change

- **Daily scheduler task:** `purge_oauth_records` deletes:
  - clients created more than 24 hours ago that no user has ever approved (`approved_at` is null)
  - expired authorization codes and access tokens
  - refresh tokens unused for 90 days
- **Password change:** the path that sets `tokens_valid_after` also deletes the user's OAuth access and refresh tokens. The grants are kept, so the client shows in Connected apps and only has to sign in again.

### 14. Frontend

- **Profile hub:** a **Connect an AI assistant** card in `frontend/app/pages/user/profile/index.vue`, visible to every user. The API tokens page is advanced-only, and OAuth users never need a token.
- **Connected apps:** a new page at `/user/profile/connected-apps`.
- **Consent page:** a new page at `/oauth/consent`.
- **API client:** `frontend/app/lib/api/user/oauth.ts`.
- **Text:** all strings go in `en-US`, and the pages follow `frontend/DESIGN.md`.

### 15. Delivery as stacked branches

| Branch | Contents |
|---|---|
| `-1` | OAuth tables, provider, auth routes, consent page, Connected apps, cleanup task, password-change revocation |
| `-2` | `mcp` dependency, `/mcp` mount, auth wiring (API tokens and OAuth), execution context, read-only tools |
| `-3` | Service refactors (Decision 8), ingredient resolver, organizer resolution, write tools, attribution |
| `-4` | Settings card, `about` fields, docs page |

## Risks / Trade-offs

- **The SDK's 2.x API may change between minors** → Pin `mcp>=2.3,<2.4` and keep SDK-specific code in `server.py` and `oauth/provider.py`.
- **claude.ai's connector flow may differ from the spec in practice** → Before merging `-1`/`-2`, connect a real claude.ai custom connector to a test deployment with a public HTTPS `BASE_URL`.
- **Sub-path deployments, like `https://host/spork`:** RFC 8414 metadata sits at the origin root, which a sub-path reverse proxy doesn't route to Spork → The docs say OAuth needs Spork at the root of its host, and API tokens still work.
- **Synchronous database work in async tools** → Run in a thread pool (Decision 7). MCP traffic from one user is light.
- **Prompt injection through imported recipe text** that reaches the model → Every destructive tool needs `confirm: true`, the model is told to ask the user before passing it, and tools never act on another user's data.
- **Registration spam** filling `oauth_clients` → Each registration's size is capped. Each address gets 20 registrations an hour, counted in memory per worker. At most 1000 clients can wait for approval, and unapproved clients are deleted after 24 hours. Approved clients are kept, so the cap counts only never-approved ones. The per-address limit trusts the address uvicorn reports, so a proxy that forwards spoofable headers weakens it, and the overall cap is the backstop.
- **A copied refresh token** → Rotation means the real client only holds the newest token. A consumed token coming back more than 30 seconds later revokes the grant's tokens. The 30 seconds let a client that refreshes twice at once stay signed in.
- **`fuzz.ratio` at 85 can link a near-miss name to the wrong food**, like "green onion" to "red onion" (~82, so not today, but close) → Results name the matched food for every ingredient, so the model and user can see what linked. The threshold matches what the UI parser already uses.
- **Removing admin powers through a user copy** relies on every check reading `user.admin` → Add a test for each admin-only path a tool can reach (recipe delete, recipe update on locked recipes).

## Migration Plan

- One Alembic migration adds the five `oauth_*` tables. It's additive, and its downgrade drops them.
- It must be tested on SQLite and PostgreSQL.
- There's no data backfill. Existing API tokens work with `/mcp` immediately.
- Rollback: revert the release and downgrade the migration. Clients just lose access.

## Open Questions

- The exact wording of tool descriptions and error messages. It's tuned while testing with real clients and doesn't affect the specs.
