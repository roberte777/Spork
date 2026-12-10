# Design

## Context

- Cookbooks are the closest existing feature (`spork/db/models/household/cookbook.py`, `spork/routes/households/controller_cookbooks.py`). They are owned by a household, but every member of the group can read them through a second repo built with `household_id=None`. Writes go through a household-scoped repo.
- Gatherings break that split. When a gathering's audience is the group, members of other households also write to it, by adding and claiming items. So a household-scoped repo can't enforce who may write.
- No model uses database `ondelete`. Cleanup happens through ORM `cascade=` on relationships (for example, `RecipeModel.meal_entries` uses `all, delete-orphan`) or through explicit code in a repo (`RepositoryUsers.delete` reassigns the user's recipes before deleting the user).
- Users change household or group in `User.update()`, called from the admin user routes. No related rows are cleaned up when that happens today.
- Timezones: only the iCal feed accepts an IANA name. It validates the name with `ZoneInfo` and doesn't store it (`mealplan_ical_service.py`). Datetimes are stored as naive UTC. Meal plan dates are plain `Date` columns.
- Frontend building blocks:
  - `RecipeSelector`: the recipe autocomplete used by the meal plan entry dialog
  - `RecipeDialogAddToShoppingList` with the `useAddToShoppingListDialog` composable
  - `BaseDialog`, `BasePageTitle`, `BaseEmptyState`
  - There's no shared date or time picker.

## Goals / Non-Goals

**Goals:**
- One service owns all access rules: visibility, edit rights, item rights, and audience membership. Controllers stay thin, and the rules can be unit-tested without HTTP.
- One routine, "unassign items whose assignee is outside the audience," serves both audience narrowing and a user changing household or group.

**Non-Goals:**
- Real-time updates. The detail page refetches after each change and on focus.
- Event-bus events or notifier options for gatherings. Notifications are out of scope, so no `EventTypes` entries are added.
- Pagination of the gathering list. A household has few gatherings, so the API returns every visible gathering.

## Decisions

### Data model

**`gatherings`** (`Gathering`, in `spork/db/models/household/gathering.py`; mixins `SqlAlchemyBase, BaseMixins`):
- `id`
- `group_id` (FK groups, indexed)
- `household_id` (FK households, indexed): the owning household
- `created_by_id` (FK users, nullable)
- `name` (String, required)
- `date` (Date, required)
- `start_time` (Time, nullable)
- `timezone` (String, required)
- `location`, `description` (String, nullable)
- `audience` (String, `household` | `group`, default `household`)

**`gathering_items`** (`GatheringItem`):
- `id`
- `gathering_id` (FK gatherings, indexed)
- `recipe_id` (FK recipes, nullable, indexed)
- `title` (String, required)
- `note` (String, nullable)
- `added_by_id` (FK users, nullable)
- `assigned_user_id` (FK users, nullable, indexed)
- `created_at` from `BaseMixins`, which gives the order the items were added in. `id` breaks ties.

Date and start time are stored as wall-clock values, with the timezone name alongside, instead of as a UTC instant. Spec reason: the gathering happens at a local time, the time is optional, and "past" depends on the gathering's own calendar day.
- Alternative: store a UTC `datetime`. Rejected because a gathering with only a date has no instant, and showing the time in the gathering's own zone would need the zone stored anyway.

### Cleanup through ORM relationships, matching the existing pattern

- `Gathering.items`: `cascade="all, delete-orphan"`. Deleting a gathering removes its items.
- `Household.gatherings` and `Group.gatherings` use the same cascade that cookbooks use (`COMMON_ARGS`). Add both names to their `auto_init` exclude lists.
- `RecipeModel.gathering_items`: `cascade="all, delete-orphan"`. This deletes the items when a recipe is deleted, the same way `meal_entries` works. Neither recipe delete path (`_delete_recipe` and `delete_many`) needs any change.
- When a user is deleted, `RepositoryUsers.delete` runs one bulk `UPDATE` per column, before the user row is deleted:
  - `gathering_items.assigned_user_id = NULL`
  - `gathering_items.added_by_id = NULL`
  - `gatherings.created_by_id = NULL`

  This sits next to `_reassign_recipes`. Alternative: relationships on `User` that null the foreign keys automatically. Rejected because three foreign keys to two tables would mean several `foreign_keys=` relationships on `User` that exist only for deletion. A visible bulk update is easier to follow.

### Unassigning items outside the audience

`GatheringService.unassign_outside_audience(...)` runs one `UPDATE` that clears `assigned_user_id` on items whose assignee is no longer in the audience. That means the user is in a different group, or the gathering's audience is `household` and the user is in a different household. It runs in two cases:
- The gathering's audience changes to `household`. It runs for that one gathering.
- `User.update()` changes a user's `group_id` or `household_id`. It runs for that user's assignments.

  For the second case, `RepositoryUsers` overrides `update` and compares the old and new ids. This catches every caller of the repo, not only the admin route.

Alternative: work out "effectively unclaimed" when reading, leaving stale assignees in the database. Rejected because every query, count, and the shopping-list preselection would need the same filter.

### Repository and visibility scoping

- `RepositoryGatherings` extends `GroupRepositoryGeneric`, scoped to the group only. Items have no `group_id` column, so `RepositoryGatheringItems` is unscoped and is only reached through a gathering the service has already loaded and checked (`get_in_gathering`). Both are registered in `AllRepositories`.
- `GatheringService` (`spork/services/household_services/gathering_service.py`) applies visibility: `household_id == user.household_id OR audience == 'group'`. It is added as an `extra_filter` clause when listing, and checked when loading by id. A gathering the user can't see raises 404, to match the spec's "behaves as though it does not exist."
- The service exposes:
  - `can_manage(gathering)`: the user is the creator, or has `can_manage_household` and `user.household_id == gathering.household_id`
  - `can_edit_item(item)`: the user is the adder, the assignee, or the gathering's creator
  - `is_in_audience(user_id)`
- Failures of the first two raise 403.

Alternative: a household-scoped repo plus a separate group read repo, as cookbooks do. Rejected because other households' members need write access to items.

### API

The controller is `spork/routes/households/controller_gatherings.py` (`BaseUserController`), with router prefix `/households/gatherings`, mounted beside the cookbooks router. It delegates everything to `GatheringService`.

| Method | Path | Body | Purpose |
|---|---|---|---|
| GET | `/` | – | `list[GatheringSummary]`, all visible gatherings |
| POST | `/` | `GatheringCreate` | create |
| GET | `/{id}` | – | `GatheringOut` with its items |
| PUT | `/{id}` | `GatheringUpdate` | edit details or audience (manager only) |
| DELETE | `/{id}` | – | hard delete (manager only) |
| GET | `/{id}/audience` | – | audience members (id, name, household) for the assignee picker |
| POST | `/{id}/items` | `GatheringItemCreate` | add an item (optional `assignedUserId`) |
| PUT | `/{id}/items/{item_id}` | `GatheringItemUpdate` | edit the title, note, or recipe (adder, assignee, or creator) |
| PUT | `/{id}/items/{item_id}/assignee` | `GatheringItemAssign` (`userId \| null`) | assign or unassign (any audience member) |
| DELETE | `/{id}/items/{item_id}` | – | remove an item (adder, assignee, or creator) |
| GET | `/recipe-usage/{recipe_id}` | – | `{ count }`: gatherings in the group that reference the recipe, for the delete warning |

- Assigning has its own endpoint because its permission (any audience member) differs from editing an item (adder, assignee, or creator).
- `recipe-usage` counts every gathering in the group, including ones the caller can't see, because the delete removes items from all of them. It returns only a number.

### Schemas (`spork/schema/household/gathering.py`)

- `GatheringAudience` (StrEnum)
- `GatheringCreate` and `GatheringUpdate`: name, date, `start_time`, timezone, location, description, audience
- `GatheringSave`: adds `group_id`, `household_id`, `created_by_id`
- `GatheringSummary`:
  - id, name, date, `start_time`, timezone, location, audience
  - `household` (id and name), `created_by` (user summary or null)
  - `item_count`, `unclaimed_count`, `is_past`
- `GatheringOut`: the summary fields plus description and `items: list[GatheringItemOut]`
- `GatheringItemCreate`, `GatheringItemUpdate`, `GatheringItemAssign`, `GatheringItemSave`
- `GatheringItemOut`: `recipe` (`RecipeSummary` or null), `added_by`, `assigned_user`, `created_at`

Rules:
- Response models extend `SporkOutModel`.
- `timezone` is validated with `ZoneInfo`, the same way `MealPlanICalQuery.validate_tz` does it.
- An item create without `recipe_id` requires `title`. With a recipe, the server sets the title from the recipe's name and checks that the recipe's `group_id` matches.
- `is_past` is computed on the server: `date < now(ZoneInfo(timezone)).date()`. The list is returned sorted by `date` and then `start_time`. The client splits it into Upcoming and Past and reverses the Past section.

### Timezone in the client

- The browser reads its timezone with `Intl.DateTimeFormat().resolvedOptions().timeZone`, as `GroupMealPlanCalendarDialog` already does.
- On create, the editor always sends it. On edit, it sends the browser timezone if the date or start time changed, and otherwise sends the stored one. That way the server needs no change-detection logic.
- To display, a composable formats `date` + `start_time` through `Intl.DateTimeFormat` with `timeZone: gathering.timezone`. It appends `timeZoneName: "short"` only when the gathering's timezone differs from the browser's.

### Frontend

- **API client:** `frontend/app/lib/api/user/household-gatherings.ts` (`GatheringsAPI`), registered in `client-user.ts` as `gatherings`.
- **Pages:** `pages/g/[groupSlug]/gatherings/index.vue` and `[id].vue`, with middleware `["auth", "group-only"]`. They follow the layout of the cookbooks and timeline pages (`BasePageTitle` with an eyebrow, `BaseEmptyState`, `BaseDialog`).
- **Components** (`components/Domain/Gathering/`):
  - `GatheringEditor`: name, date, time, location, description, audience. It shows the narrowing warning, counting items whose assignee's household differs from the owning household.
  - `GatheringCard`: a list entry
  - `GatheringItemDialog`: a recipe or free-text toggle, using `RecipeSelector` for recipes, plus note and assignee
  - `GatheringItemRow`: duplicate badge, adder ("former member" when null), claim and assign controls
  - `GatheringAssigneeSelect`
- **Date and time inputs:** native `type="date"` and `type="time"` fields (the time one matches `GroupWebhookEditor`). They give phones their own pickers, and `MealPlanDatePicker` is tied to meal plan entry types.
- **Duplicates:** items that share a `recipe_id`, worked out on the client.
- **Shopping list:** `RecipeDialogAddToShoppingList` has no recipe-level selection, so `GatheringShoppingListDialog` adds a first step: a checklist of the gathering's recipe items, with the current user's assigned items checked. The chosen recipes then go to the existing dialog (through `useAddToShoppingListDialog`) as `RecipeWithScale` with scale 1. The existing dialog doesn't change.
- **Navigation:** a `topLinks` entry in `DefaultLayout.vue` placed after Cookbooks (`restricted: true`), with an icon from `$globals.icons`. `AppMoreSheet` turns it into a tile automatically.
- **Recipe delete:** `RecipeContextMenuContent.vue` fetches `recipe-usage` when the delete dialog opens, and adds a pluralized warning line when the count is above zero.
- **Strings:** all new text goes under a `gathering` key in `frontend/app/lang/messages/en-US.json`.

## Risks / Trade-offs

- [`RepositoryUsers.update` override misses a path that writes `household_id` directly, such as invitations at registration] → Registration creates a new user with no assignments, so there's nothing to unassign. Tests cover the admin move path.
- [The recipe-usage count reveals that hidden gatherings exist] → It returns only a number, scoped to the caller's group. Anyone who can delete the recipe can already see it.
- [A clock or timezone database mismatch between server and client makes `is_past` disagree around midnight] → `is_past` only affects sorting, so a short disagreement does no harm.
- [Two people claim the same item at once] → Last write wins. The detail page refetches after each mutation, so the loser sees the current assignee.

## Migration Plan

- One Alembic revision (`just py-migrate "add gatherings"`) creates both tables with their indexes and foreign keys. Test it with `just py-test` on SQLite and with the PostgreSQL config.
- No data backfill. The downgrade drops both tables.
