# Tasks

## 1. Data model and migration

- [x] 1.1 Add `Gathering` and `GatheringItem` models in `spork/db/models/household/gathering.py`, following design.md "Data model". Export them from `spork/db/models/household/__init__.py`. Verify with `uv run python -c "import spork.db.models._all_models"`.
- [x] 1.2 Add the cascade relationships `Household.gatherings`, `Group.gatherings`, `Gathering.items` and `RecipeModel.gathering_items`, and add the new names to the `auto_init` exclude lists. Verify that `just py-mypy` passes.
- [x] 1.3 Generate the migration with `just py-migrate "add gatherings"` and review its indexes, foreign keys and downgrade. Verify that `just py-test` runs green on SQLite and that the migration upgrades and downgrades cleanly under `just py-postgres`.

## 2. Schemas, repositories and code generation

- [x] 2.1 Add the schemas in `spork/schema/household/gathering.py`: `GatheringAudience`, `GatheringCreate`, `GatheringUpdate`, `GatheringSave`, `GatheringSummary`, `GatheringOut`, `GatheringItemCreate`, `GatheringItemUpdate`, `GatheringItemAssign`, `GatheringItemSave` and `GatheringItemOut`. Add `ZoneInfo` timezone validation and the rule that an item needs either a title or a recipe. Verify with unit tests in `tests/unit_tests/schema_tests/` for an invalid timezone and for an item with neither a title nor a recipe.
- [x] 2.2 Add `RepositoryGatherings` and `RepositoryGatheringItems` (both `GroupRepositoryGeneric`) and register them in `AllRepositories`. Verify that a unit test creates a gathering and an item through the repos and reads them back.
- [x] 2.3 Run `just generate`. Verify that the schema `__init__.py` exports, the TypeScript types in `frontend/app/lib/api/types/` and the pytest route helpers include the gathering names.

## 3. Service: access rules and cleanup

- [x] 3.1 Implement `GatheringService` in `spork/services/household_services/gathering_service.py`. Include the visibility filter, `can_manage`, `can_edit_item`, `is_in_audience`, the group check for recipes, server-set item titles and `is_past`. Verify with unit tests covering each permission rule in the spec and `is_past` across a timezone boundary.
- [x] 3.2 Implement `unassign_outside_audience`, both for a single gathering and for a single user. Verify with unit tests: narrowing a gathering, and a user moving household or group, each clear only the assignments that left the audience.
- [x] 3.3 In `RepositoryUsers.delete`, null `assigned_user_id`, `added_by_id` and `created_by_id`. Override `RepositoryUsers.update` so it calls `unassign_outside_audience` when the group or household changes. Verify with integration tests: an admin deletes a user, and an admin moves a user to another household. Both match the "Removing a user" scenarios.
- [x] 3.4 Verify with an integration test that deleting a recipe removes its gathering items, and that `delete_many` does the same ("Deleting a recipe removes its items").

Note: the permission rules and the unassign routine are tested through the integration tests in 4.1 and 4.2, which use real users in several households. `tests/unit_tests/schema_tests/test_gathering_schema.py` covers the timezone, `is_past` and item-validation rules.

## 4. API

- [x] 4.1 Add `spork/routes/households/controller_gatherings.py` with every endpoint in the design.md API table, and mount it in `spork/routes/households/__init__.py`. Run `just generate` again for the route helpers. Verify with integration tests in `tests/integration_tests/user_household_tests/test_gatherings.py` that cover create, read, update, delete, items, assignment and `recipe-usage`.
- [x] 4.2 Add cross-boundary integration tests using `h2_user` and `g2_user`:
  - visibility for household and group audiences
  - 403 on manager-only and adder/assignee/creator-only actions
  - rejecting an assignee outside the audience
  - rejecting a recipe from another group
  - a household manager can edit a gathering after its creator is deleted

  Verify that `just py-test -k gathering` passes.
- [x] 4.3 Verify that `just py-check` passes (format, lint, mypy and tests).

## 5. Frontend: API client and shared logic

- [ ] 5.1 Add `GatheringsAPI` in `frontend/app/lib/api/user/household-gatherings.ts` and register it as `gatherings` in `client-user.ts`. Verify that `just ui-check` type-checks.
- [ ] 5.2 Add a composable that formats a gathering's date and time in its timezone, adding the short timezone name only when it differs from the browser's. Add a helper that splits gatherings into upcoming and past and orders them. Verify with Vitest tests covering the same-zone and other-zone formatting and the ordering in "Gathering list ordering".
- [ ] 5.3 Add the `gathering.*` strings to `frontend/app/lang/messages/en-US.json`, and the strings for the server's error messages to `spork/lang/messages/en-US.json`. Verify that no component in sections 6–7 has hardcoded user-facing text.

## 6. Frontend: pages and components

- [ ] 6.1 Read `frontend/DESIGN.md`. Build `GatheringEditor` with the date menu, time field, audience choice and the narrowing warning, and send the timezone as design.md "Timezone in the client" describes. Verify in the browser (frontend-e2e skill) that create and edit work and that the warning shows the right count.
- [ ] 6.2 Build `pages/g/[groupSlug]/gatherings/index.vue` with `GatheringCard`, an upcoming list, a collapsed Past section and an empty state. Verify in the browser on desktop and at phone width, in light and dark mode.
- [ ] 6.3 Build `pages/g/[groupSlug]/gatherings/[id].vue` with Unclaimed and Who's bringing what (grouped by assignee), `GatheringItemRow` (duplicate badge, "former member" adder, claim and assign), `GatheringItemDialog` (`RecipeSelector` or free text) and `GatheringAssigneeSelect`. Edit and remove controls appear only where the user has rights. Verify in the browser with two users from different households on a group-audience gathering.
- [ ] 6.4 Add the "Add to shopping list" action using `useAddToShoppingListDialog` and `RecipeDialogAddToShoppingList`. Preselect the user's assigned recipe items (add a `selected` prop to the dialog if needed) and leave out free-text items. Verify in the browser that the ingredients of the preselected recipes land on the chosen list.
- [ ] 6.5 Add a Gatherings `topLinks` entry after Cookbooks in `DefaultLayout.vue`. Verify that it shows in the desktop sidebar and as a More-sheet tile at phone width.
- [ ] 6.6 Add the gathering-count warning to the recipe delete dialog in `RecipeContextMenuContent.vue`, using `recipe-usage`. Verify in the browser that it appears for a recipe on gatherings and not for other recipes.
- [ ] 6.7 Check that every action works without hover, motion honors reduced-motion and the pages print acceptably, as `CONTRIBUTING.md` and `DESIGN.md` require. Verify that `just ui-check` passes.

## 7. Documentation and integration

- [ ] 7.1 Add Gatherings to `docs/docs/documentation/getting-started/features.md`, covering audiences, claiming items and who can edit. Verify that `just docs` renders the page.
- [ ] 7.2 Run an end-to-end pass in the browser: create a group-audience gathering, have a second household add and claim items, narrow the audience, delete a recipe that's on the gathering, then delete the gathering. Verify that every step matches the spec scenarios, and that `just py-check` and `just ui-check` both pass.

## Workflow follow-up

- Implement with `/openspec-apply-change`, then archive with `/openspec-archive-change` once the PR is reviewed.
