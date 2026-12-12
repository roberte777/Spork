# mcp-server Specification

## Purpose

Lets an AI assistant work with a user's recipes, meal plans and shopping lists over the Model Context Protocol, with exactly the access that user has in the Spork UI and no more.

## Requirements

### Requirement: MCP endpoint
The system SHALL serve an MCP server over streamable HTTP at `/mcp`. It SHALL always be on, with no setting to disable it, and SHALL not depend on session state between requests.

#### Scenario: Client initializes
- **WHEN** an authenticated client sends an MCP `initialize` request to `/mcp`
- **THEN** the system responds with its server info and the tools capability

#### Scenario: Requests spread across workers
- **GIVEN** Spork running with more than one worker process
- **WHEN** a client's `initialize` and `tools/call` requests reach different workers
- **THEN** both succeed

### Requirement: MCP authentication
`/mcp` SHALL accept, as `Authorization: Bearer`, either an OAuth access token issued by Spork or an existing long-lived API token. Any other request SHALL get 401 with a `WWW-Authenticate` header that points to the protected resource metadata whenever OAuth is available.

#### Scenario: API token
- **WHEN** a client calls `/mcp` with a valid long-lived API token
- **THEN** the request runs as that token's user

#### Scenario: OAuth access token
- **WHEN** a client calls `/mcp` with a valid OAuth access token
- **THEN** the request runs as the user who approved the client

#### Scenario: No token
- **GIVEN** OAuth is available
- **WHEN** a client calls `/mcp` without an `Authorization` header
- **THEN** the system responds 401 with `WWW-Authenticate` naming `/.well-known/oauth-protected-resource/mcp`

#### Scenario: Browser session cookie only
- **WHEN** a request to `/mcp` carries a valid Spork session cookie but no `Authorization` header
- **THEN** the system responds 401

#### Scenario: Revoked API token
- **GIVEN** an API token the user deleted
- **WHEN** a client calls `/mcp` with it
- **THEN** the system responds 401

### Requirement: Tools act as the signed-in user
Every tool SHALL run as the authenticated user, inside that user's group and household, and SHALL apply the same permission checks the UI applies to that user. Privileges that only exist because a user is an admin SHALL NOT be available through MCP.

#### Scenario: Another group's recipe
- **WHEN** a tool is asked for a recipe that belongs to a different group
- **THEN** it returns a not-found tool error

#### Scenario: Locked recipe
- **GIVEN** a recipe locked by its owner
- **WHEN** another user calls `update_recipe` on it
- **THEN** it returns a permission tool error and the recipe is unchanged

#### Scenario: Admin deleting someone else's recipe
- **GIVEN** an admin user and a recipe owned by another user
- **WHEN** the admin calls `delete_recipe` on it with `confirm: true`
- **THEN** it returns a permission tool error and the recipe still exists

### Requirement: Tool catalog
The server SHALL expose exactly the 25 tools named below, each with a description and an input schema, and no others.

#### Scenario: Client lists tools
- **WHEN** a client sends `tools/list`
- **THEN** the response contains exactly `search_recipes`, `get_recipe`, `create_recipe`, `update_recipe`, `delete_recipe`, `import_recipe_from_url`, `set_recipe_image_from_url`, `list_tags`, `list_categories`, `list_tools`, `list_cookbooks`, `search_foods`, `search_units`, `list_labels`, `get_meal_plan`, `add_meal_plan_entry`, `update_meal_plan_entry`, `delete_meal_plan_entry`, `list_shopping_lists`, `get_shopping_list`, `add_shopping_list_items`, `add_recipe_to_shopping_list`, `check_shopping_list_items`, `remove_shopping_list_items` and `delete_shopping_list`, each with a description and an input schema

### Requirement: Tool result format
Successful tools SHALL return JSON structured content holding ids, names, slugs, and a link to the item in the Spork UI where the item has a page there. List tools and `search_recipes` SHALL return summaries with pagination (page, per-page, total). The batch name searches (`search_foods`, `search_units`) SHALL return one result per name searched, each with the name, whether it matched exactly, the total match count and the closest matches. Failures SHALL be returned as tool errors with a message the model can act on, not as protocol errors.

#### Scenario: Search results
- **WHEN** a client calls `search_recipes` with `per_page: 10`
- **THEN** the result holds at most 10 recipe summaries, each with id, slug, name and UI link, plus the page number and total count

#### Scenario: Bad input
- **WHEN** a client calls `get_recipe` with a slug that doesn't exist
- **THEN** the call returns a tool error saying no recipe has that slug

### Requirement: Recipe search
`search_recipes` SHALL find recipes the user can see in the UI. It SHALL filter by free text and by tags, categories, tools and foods (named by name or slug), and by cookbook, and SHALL paginate.

#### Scenario: Filter by tag and text
- **GIVEN** recipes "Chicken Chili" tagged "weeknight" and "Chicken Pot Pie" without that tag
- **WHEN** a client calls `search_recipes` with text "chicken" and tag "weeknight"
- **THEN** only "Chicken Chili" is returned

### Requirement: Recipe read
`get_recipe` SHALL return a recipe by slug or id with every authorable field: name, description, servings, prep, cook and total time, ingredients, steps and notes, each with an id and any section it starts, step timers, a version, tags, categories, tools, nutrition, source URL, image link and UI link.

#### Scenario: Read by slug
- **WHEN** a client calls `get_recipe` with slug `chicken-chili`
- **THEN** the result holds that recipe's full content, including each ingredient's quantity, unit, food and note

### Requirement: Recipe creation
`create_recipe` SHALL create a recipe owned by the user from structured fields: name (required), description, servings, prep, cook and total time, ingredients, instructions, notes, tags, categories, tools, nutrition and source URL. It SHALL apply the household's default recipe settings.

#### Scenario: Create a full recipe
- **WHEN** a client calls `create_recipe` with a name, ingredients whose foods and units all exist, two instruction sections, and the tag "weeknight"
- **THEN** the recipe is created with that content and the result includes its slug and UI link

#### Scenario: Missing name
- **WHEN** a client calls `create_recipe` without a name
- **THEN** it returns a tool error and nothing is created

### Requirement: Structured ingredients only
Recipe authoring tools SHALL accept ingredients only as structured entries, `{quantity, unit, food, note, recipe}` (all optional, at least one present), with an optional `section` that starts a section at that entry, and SHALL NOT accept free-text ingredient lines for parsing.

#### Scenario: Section title and ingredients
- **WHEN** a client sends ingredients `[{section: "Sauce", quantity: 2, unit: "tablespoon", food: "butter"}]`
- **THEN** the recipe shows a "Sauce" section containing "2 tablespoons butter"

#### Scenario: Free-text line
- **WHEN** a client sends an ingredient as the plain string `"2 cups flour"`
- **THEN** the call is rejected by input validation and nothing is saved

#### Scenario: Note only
- **WHEN** a client sends `{note: "salt to taste"}`
- **THEN** the ingredient is saved with that note and no food or unit

### Requirement: Food and unit matching
Each food and unit name in a recipe write SHALL be matched against the group's foods and units by name, plural name, alias and (for units) abbreviation, ignoring case, accents and punctuation. An exact match SHALL link the ingredient to the existing food or unit. A name that only resembles an existing one SHALL NOT be linked to it, and SHALL be treated as unmatched with the closest existing names suggested.

#### Scenario: Plural matches singular
- **GIVEN** a food "chicken breast" with plural "chicken breasts"
- **WHEN** an ingredient names the food "chicken breasts"
- **THEN** it is linked to the existing "chicken breast" food and no food is created

#### Scenario: Unit abbreviation
- **GIVEN** a unit "tablespoon" with abbreviation "tbsp"
- **WHEN** an ingredient names the unit "tbsp"
- **THEN** it is linked to the "tablespoon" unit

#### Scenario: Close but distinct food
- **GIVEN** a food "peas" and no food "pears"
- **WHEN** an ingredient names the food "pears"
- **THEN** nothing is saved and the tool error lists "pears" as unmatched, with "peas" as the first suggestion

### Requirement: Unmatched names block the write
If any food or unit name in a recipe write matches nothing and is not listed in `new_foods` or `new_units`, the tool SHALL save nothing and SHALL return every unmatched name with up to five of the closest existing foods or units.

#### Scenario: Unknown food
- **GIVEN** a food "garlic" and no food "garlic bulb"
- **WHEN** a client calls `create_recipe` with an ingredient naming the food "garlic bulb"
- **THEN** no recipe is created
- **AND** the tool error lists "garlic bulb" with "garlic" among its suggestions

### Requirement: Explicit creation of foods and units
A food or unit SHALL be created only when its exact name appears in the call's `new_foods` or `new_units` list. A listed name that matches an existing food or unit exactly (by name, plural name, alias or abbreviation) SHALL be rejected, with nothing saved and the existing match returned. A listed name that only resembles an existing one SHALL be created. The result SHALL list every food and unit the call created.

A `new_foods` entry SHALL be a name or a name with a shopping list label. The label SHALL match one of the group's labels by name, ignoring case, and SHALL be set on the created food. A label that matches none SHALL save nothing and SHALL return up to five of the closest labels. Labels SHALL NOT be created.

#### Scenario: New food with a label
- **GIVEN** a label "Spices" and no food resembling "shawarma seasoning"
- **WHEN** a client calls `create_recipe` with an ingredient naming "shawarma seasoning" and `new_foods: [{"name": "shawarma seasoning", "label": "spices"}]`
- **THEN** the food "shawarma seasoning" is created with the label "Spices"

#### Scenario: New food with an unknown label
- **GIVEN** a label "Canned Goods" and no label "Canned Good"
- **WHEN** a client lists `{"name": "tomato paste", "label": "Canned Good"}` in `new_foods`
- **THEN** nothing is saved and the tool error names "Canned Goods" as the closest label

#### Scenario: New food listed
- **GIVEN** no food resembling "gochujang"
- **WHEN** a client calls `create_recipe` with an ingredient naming the food "gochujang" and `new_foods: ["gochujang"]`
- **THEN** the food "gochujang" is created, the recipe links to it, and the result lists "gochujang" as created

#### Scenario: Listed name duplicates an existing food
- **GIVEN** a food "chicken breast" with plural "chicken breasts"
- **WHEN** a client lists "chicken breasts" in `new_foods`
- **THEN** nothing is saved and the tool error names "chicken breast" as the existing match

#### Scenario: Listed name resembles an existing food
- **GIVEN** a food "peas"
- **WHEN** a client lists "pears" in `new_foods` and an ingredient names the food "pears"
- **THEN** the food "pears" is created and the ingredient links to it

### Requirement: Organizers by name
Recipe writes SHALL take tags, categories and tools by name. Each name SHALL link to an existing organizer with the same name ignoring case, and SHALL create one when none exists.

#### Scenario: Existing tag with different case
- **GIVEN** a tag "Weeknight"
- **WHEN** a client creates a recipe with tag "weeknight"
- **THEN** the recipe is linked to the existing "Weeknight" tag and no tag is created

#### Scenario: New category
- **GIVEN** no category "Korean"
- **WHEN** a client creates a recipe with category "Korean"
- **THEN** the category "Korean" is created and linked

### Requirement: Recipe update
`update_recipe` SHALL change only what the call names: scalar fields it includes, ingredients, steps and notes it names by id, tags, categories and tools it adds or removes by name, and nutrition values it includes. Every entry the call doesn't name SHALL keep everything it has, including step links, step timers, substitutions and original text. It SHALL use the same ingredient and organizer rules as creation.

#### Scenario: Change only the servings
- **WHEN** a client calls `update_recipe` with the current version and only `servings: 6`
- **THEN** the servings become 6 and every other field is unchanged

#### Scenario: The result lists what changed
- **WHEN** an update changes an ingredient's unit, adds an ingredient before it, and sets a step's summary
- **THEN** the result's `changes` has one line for each, naming the entry by the id it had and the id it has now, before → after as the recipe page shows it, and nothing for entries that only shifted position

#### Scenario: The result's version is current
- **WHEN** a client sends a second update with the version the first update's result returned
- **THEN** the second update is saved

### Requirement: Recipe update checks the version
`update_recipe` SHALL require the `version` from `get_recipe`, and SHALL save nothing when the recipe's editable content changed since that version.

#### Scenario: Recipe edited since it was read
- **GIVEN** a client read a recipe, and the user then edited its description in Spork
- **WHEN** the client calls `update_recipe` with the version it read
- **THEN** it returns a tool error telling it to read the recipe again, and nothing is saved

### Requirement: Recipe lists are edited by id
`update_recipe` SHALL edit ingredients, steps and notes by the ids `get_recipe` returned: update by id, add after an id, remove by id, and reorder. A call that names an unknown id, or uses one inconsistently, SHALL save nothing.

#### Scenario: Edit one ingredient
- **GIVEN** a recipe whose steps link to its two ingredients
- **WHEN** a client updates the quantity of ingredient `i2` only
- **THEN** `i2` has the new quantity, keeps its step link and substitutions and drops its original text, and `i1` is unchanged

#### Scenario: Remove one step and add another
- **GIVEN** a recipe with two steps, each linked to an ingredient
- **WHEN** a client removes `s1` and adds a step after `s2`
- **THEN** the remaining step keeps its own link and the new step has none

#### Scenario: Step text edited without its timer
- **WHEN** a client changes the text of a step that has a timer and leaves the timer alone
- **THEN** the timer is kept and the result warns that it may no longer match

#### Scenario: Step title set on a timed step
- **WHEN** a client sets only the summary of a step that has a timer, or sends its text unchanged
- **THEN** the result has no timer warning

#### Scenario: Sections set while reordering
- **WHEN** one call reorders ingredients and sets new sections on the entries it moves
- **THEN** the result has no warning about sections moving, since only a heading an entry had before the call can move with it

#### Scenario: Unknown id
- **WHEN** a client updates ingredient `i9` on a recipe with one ingredient
- **THEN** it returns a tool error naming `i9`, and nothing is saved

#### Scenario: Failed write leaves nothing behind
- **WHEN** an update that adds a new tag fails because the new name is taken
- **THEN** the tag it created is deleted again

### Requirement: Recipe import from URL
`import_recipe_from_url` SHALL scrape the URL the same way the UI's import does, including the image, and SHALL create a recipe owned by the user. Before saving, it SHALL link each ingredient line whose parsed food, and unit if it names one, match the group's exactly, by the same rule as recipe writes. It SHALL refuse a URL a recipe of the group was already saved from, unless the call passes `allow_duplicate: true`.

#### Scenario: Import succeeds
- **WHEN** a client calls `import_recipe_from_url` with a recipe page URL
- **THEN** a recipe is created from that page and the result includes its slug and UI link

#### Scenario: Ingredient lines that match are linked
- **GIVEN** the group has the foods butter and scallion, and the unit tablespoon
- **WHEN** a client imports a page listing "2 tablespoons butter, softened" and "2 unit Scallions"
- **THEN** the first is saved as 2 tablespoon butter with the note "softened" and the second as 2 scallion with no unit, each keeping its line as original text

#### Scenario: Ingredient lines that don't match stay as text
- **WHEN** an imported line names a food or unit the group doesn't have, or offers alternatives ("butter or oil")
- **THEN** the line is saved as text, unlinked

#### Scenario: Imported ingredients aren't linked to foods
- **WHEN** an import saves ingredients that link to no food or recipe
- **THEN** the result's warnings say how many, name their ids, say to link each to a food with `update_recipe`, setting a quantity and unit only where the line states them, and asking the user before creating any food or unit, and show what the parser read in each line with the closest existing foods or units

#### Scenario: Page already imported
- **GIVEN** a recipe of the group was saved from a URL
- **WHEN** a client imports that URL, with or without a trailing slash
- **THEN** it returns a tool error naming that recipe and `allow_duplicate`, and nothing is created; with `allow_duplicate: true` the page is imported again

#### Scenario: Imported ingredient lines read as section headings
- **WHEN** an import saves an ingredient whose only text is a short line ending in a colon, such as "For the sauce:"
- **THEN** the result's warnings name it and the ingredient its text belongs on as `section`, or say to remove it when no ingredient follows, and it is left out of the unlinked count

#### Scenario: Import may have broken steps
- **WHEN** an imported step has no text, repeats an earlier step, or is a short line ending in a colon
- **THEN** the result's warnings name those steps and say to propose a fix and ask the user first

#### Scenario: Page has no recipe
- **WHEN** the URL has no recipe the scraper can read
- **THEN** it returns a tool error and nothing is created

#### Scenario: URL Spork can't fetch
- **WHEN** the URL's host doesn't exist, or points at a private or local address
- **THEN** it returns a tool error saying which, and nothing is created

### Requirement: Recipe image from URL
`set_recipe_image_from_url` SHALL download the image at the URL and set it as the recipe's image, applying the same validation as the UI's image-from-URL action.

#### Scenario: URL is not an image
- **WHEN** a client calls `set_recipe_image_from_url` with a URL that returns HTML
- **THEN** it returns a tool error and the image is unchanged

### Requirement: Destructive calls require confirmation
`delete_recipe`, `delete_meal_plan_entry`, `remove_shopping_list_items` and `delete_shopping_list` SHALL do nothing unless called with `confirm: true`. Their descriptions SHALL tell the model to get the user's approval before passing it.

#### Scenario: Delete without confirm
- **WHEN** a client calls `delete_recipe` without `confirm`
- **THEN** it returns a tool error saying confirmation is required, and the recipe still exists

#### Scenario: Delete with confirm
- **WHEN** a client calls `delete_recipe` on a recipe the user owns with `confirm: true`
- **THEN** the recipe is deleted

### Requirement: MCP edits are attributed
When an MCP tool creates or updates a recipe, the system SHALL add a recipe timeline event naming the user and the client: the OAuth client name, or the API token's name.

#### Scenario: Recipe created through OAuth client
- **WHEN** a user's "Claude" client creates a recipe
- **THEN** the recipe's timeline shows an event that it was created by that user via "Claude"

#### Scenario: Recipe updated through API token
- **GIVEN** an API token named "claude-code"
- **WHEN** it updates a recipe
- **THEN** the recipe's timeline shows an event that it was updated via "claude-code"

### Requirement: Organizer, food and unit lookup
`list_tags`, `list_categories`, `list_tools` and `list_cookbooks` SHALL return the group's organizers and the cookbooks the user can see. `list_labels` SHALL return the group's shopping list labels. `search_foods` and `search_units` SHALL take a list of up to 50 names and SHALL return, for each name in order, its closest matching foods or units and whether the first is an exact match that a write would link to.

#### Scenario: Search foods
- **GIVEN** foods "garlic" and "garlic powder"
- **WHEN** a client calls `search_foods` with the names "garlic"
- **THEN** both are returned for "garlic", "garlic" first and marked exact

#### Scenario: Search several foods at once
- **GIVEN** foods "garlic" and "cumin" and no food resembling "saffron"
- **WHEN** a client calls `search_foods` with the names "garlic", "cumin" and "saffron"
- **THEN** the result has one entry per name in that order, the last with no matches

### Requirement: Meal plan read
`get_meal_plan` SHALL return the household's meal plan entries for a start and end date, ordered by date and position, each with its date, entry type, recipe summary or title and text.

#### Scenario: One week
- **WHEN** a client calls `get_meal_plan` for Monday to Sunday
- **THEN** every entry dated in that range is returned and none outside it

### Requirement: Meal plan entries
`add_meal_plan_entry` and `update_meal_plan_entry` SHALL accept a date, an entry type (breakfast, lunch, dinner, side, snack, drink or dessert), and either a recipe (by slug or id) or a free-text title with optional text.

#### Scenario: Free-text entry
- **WHEN** a client adds an entry on Friday of type dinner with title "Leftovers"
- **THEN** the meal plan shows "Leftovers" for Friday dinner with no recipe

#### Scenario: Move an entry
- **WHEN** a client calls `update_meal_plan_entry` with a new date
- **THEN** the entry appears on the new date and no longer on the old one

#### Scenario: Recipe from another group
- **WHEN** a client adds an entry with a recipe from a different group
- **THEN** it returns a not-found tool error and nothing is added

### Requirement: Shopping list read
`list_shopping_lists` SHALL return the household's shopping lists. `get_shopping_list` SHALL return one list with its items, each with its id, quantity, unit, food, note, label and checked state.

#### Scenario: Read a list
- **WHEN** a client calls `get_shopping_list` with a list's id
- **THEN** the result holds every item on that list, checked and unchecked

### Requirement: Adding shopping list items
`add_shopping_list_items` SHALL add items given as `{quantity, unit, food, note}`, merging with matching items on the list as the UI does. Food and unit names SHALL be matched like recipe ingredients. An unmatched name SHALL save nothing and return suggestions, and this tool SHALL NOT create foods or units.

#### Scenario: Free-text item
- **WHEN** a client adds `{note: "paper towels"}`
- **THEN** "paper towels" appears on the list

#### Scenario: Unknown food
- **WHEN** a client adds an item naming a food that matches nothing
- **THEN** nothing is added and the tool error lists suggestions

### Requirement: Adding a recipe to a shopping list
`add_recipe_to_shopping_list` SHALL add a recipe's ingredients to a list, multiplied by an optional `scale` (default 1), merging with matching items as the UI does.

#### Scenario: Doubled recipe
- **GIVEN** a recipe with "1 cup rice"
- **WHEN** a client adds it to a list with `scale: 2`
- **THEN** the list has 2 cups of rice from that recipe

### Requirement: Checking and removing items
`check_shopping_list_items` SHALL set items checked or unchecked. `remove_shopping_list_items` SHALL delete the named items, and `delete_shopping_list` SHALL delete a whole list, both only with confirmation.

#### Scenario: Check items
- **WHEN** a client calls `check_shopping_list_items` with two item ids and `checked: true`
- **THEN** both items are checked

#### Scenario: Remove items
- **WHEN** a client calls `remove_shopping_list_items` with an item id and `confirm: true`
- **THEN** the item is no longer on the list

### Requirement: Connect an AI assistant card
User settings SHALL show every user a Connect an AI assistant card with the `/mcp` URL, a copy button, and short instructions for adding it as a claude.ai custom connector and to Claude Code. When OAuth is unavailable, the card SHALL say why and that only API tokens will work.

#### Scenario: OAuth available
- **GIVEN** `BASE_URL` is `https://spork.example.com`
- **WHEN** a user opens their settings
- **THEN** the card shows `https://spork.example.com/mcp` with a copy button and instructions for claude.ai and Claude Code

#### Scenario: BASE_URL not set
- **GIVEN** `BASE_URL` is the default
- **WHEN** a user opens their settings
- **THEN** the card warns that claude.ai and the Claude apps can't connect until an admin sets `BASE_URL` to an HTTPS address, and that API tokens still work

### Requirement: MCP documentation
The documentation site SHALL have a page explaining how to connect claude.ai, the Claude apps and Claude Code, what the tools can and can't do, how food creation and delete confirmation work, and how to revoke access.

#### Scenario: Docs page exists
- **WHEN** a user opens the docs navigation
- **THEN** a page about connecting an AI assistant is listed, and the API usage page links to it
