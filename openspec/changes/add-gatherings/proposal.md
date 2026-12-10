# Proposal

## Why

Families and groups using Spork plan get-togethers (a Christmas dinner, a potluck) outside the app, even though the recipes already live in Spork. There's no shared place to collect "what are we making" and "who's bringing what" for one occasion, across the people in a household or a whole group.

## What Changes

- Add **Gatherings**: a single-day occasion with a name, date, optional start time, optional location, and optional description. It stores the creator's IANA timezone, and times are shown in that timezone.
- A gathering belongs to its creator's household. Its **audience** is either that household (the default) or the whole group, chosen for each gathering.
- Add **gathering items**: a group recipe or a free-text entry, with an optional note. Each item records who added it and has an optional **assignee**. With no assignee, the item is an idea ("we want to make this"). With an assignee, it's a commitment ("Sam is bringing it").
- Anyone in the audience can add items, claim them, and assign or unassign any audience member. There is no voting and no approval step.
- Edit and delete rights: the creator or the household's managers can edit or delete a gathering. An item's adder, its assignee, or the gathering's creator can edit or remove that item.
- Lifecycle rules:
  - Deleting a recipe removes its items, and the recipe-delete confirmation warns about this.
  - When a user leaves or is deleted, their assignments go back to unclaimed.
  - Narrowing the audience from group to household unassigns anyone outside the household, after a warning.
  - Deleting a gathering is permanent.
- "Past" gatherings (after the end of their date, in their timezone) only sort into a separate section. Nothing is locked.
- New pages at `/g/[groupSlug]/gatherings` (list) and `/g/[groupSlug]/gatherings/[id]` (detail), plus a **Gatherings** link in the main navigation next to Timeline and Cookbooks.
- "Add to shopping list" on a gathering reuses the existing recipe-to-shopping-list dialog. It lists the gathering's recipe items, with the current user's assigned items preselected.
- Out of scope: meal planner integration, notifications and webhooks, guest share links, headcount and serving scaling, course or category slots, and voting.

## Capabilities

### New Capabilities

- `gatherings`: creating and managing gatherings (details, timezone, audience, visibility, permissions, past/upcoming ordering), their items (recipe or free-text, adder, assignee, claiming), lifecycle effects of recipe/user deletion, and adding a gathering's recipes to a shopping list.

### Modified Capabilities

None. `openspec/specs/` has no capabilities yet.

## Impact

- **Database**: new `gatherings` and `gathering_items` tables (Alembic migration, tested on SQLite and PostgreSQL), with foreign keys to groups, households, users, and recipes.
- **Backend**:
  - New models, a repository, schemas (`GatheringCreate/Update/Save/Out/Summary`, `GatheringItemCreate/Update/Save/Out`), a service, and a controller under `spork/routes/households/`.
  - The recipe-deletion and user-removal paths change so they clean up gathering items.
- **API**: new `/api/households/gatherings` endpoints. The TypeScript types are regenerated with `just generate`.
- **Frontend**:
  - A new API client, list and detail pages, and domain components.
  - A new nav entry in `DefaultLayout.vue`, which the mobile More sheet picks up automatically.
  - The recipe-delete dialog shows the gathering warning.
  - New `en-US` strings.
- **Dependencies**: none new. Timezone handling uses Python's `zoneinfo` and the browser's `Intl` API.
