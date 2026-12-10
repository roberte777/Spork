# Spec Delta

## Purpose

Lets the members of a household or group plan a single-day get-together in Spork: they collect the recipes and other items they want to make, and record who is bringing each one.

## ADDED Requirements

### Requirement: Create a gathering
Any signed-in member of a group SHALL be able to create a gathering. A gathering has a required name and a required date. It can also have a start time, a location, and a description. The creator becomes the gathering's creator, and the gathering belongs to the creator's household.

#### Scenario: Member creates a gathering with only required fields
- **WHEN** a signed-in user submits a gathering with a name, a date, and a timezone
- **THEN** the gathering is created with that user as creator and the user's household as owner
- **AND** its start time, location, and description are empty

#### Scenario: Name or date missing
- **WHEN** a user submits a gathering without a name or without a date
- **THEN** the request is rejected with a validation error and nothing is created

### Requirement: Gathering timezone
Every gathering SHALL store an IANA timezone name. The client sends its own timezone when it creates a gathering and whenever it changes the gathering's date or start time. The date and start time are stored as wall-clock values in that timezone.

#### Scenario: Client timezone is stored
- **WHEN** a user in `America/Chicago` creates a gathering
- **THEN** the gathering's timezone is `America/Chicago`

#### Scenario: Editing the date updates the timezone
- **WHEN** a user in `America/New_York` changes the date of a gathering stored in `America/Chicago`
- **THEN** the gathering's timezone becomes `America/New_York`

#### Scenario: Invalid timezone
- **WHEN** a request supplies a timezone that is not a valid IANA name
- **THEN** the request is rejected with a validation error

### Requirement: Display times in the gathering's timezone
The UI SHALL show a gathering's date and start time in the gathering's own timezone. When the viewer's timezone differs, the UI SHALL also show the timezone's abbreviation.

#### Scenario: Viewer in the same timezone
- **WHEN** a viewer whose browser is in the gathering's timezone opens it
- **THEN** the start time is shown without a timezone label

#### Scenario: Viewer in another timezone
- **WHEN** a viewer in `America/New_York` opens a gathering stored in `America/Chicago` that starts at 19:00
- **THEN** the start time is shown as 7:00 PM with a Central timezone abbreviation

### Requirement: Gathering audience
Each gathering SHALL have an audience: `household` (the default) or `group`. A household audience is the members of the gathering's owning household. A group audience is every member of the owning household's group.

#### Scenario: Default audience
- **WHEN** a gathering is created without an audience
- **THEN** its audience is `household`

#### Scenario: Group audience
- **WHEN** a gathering is created with audience `group`
- **THEN** members of every household in the group are in its audience

### Requirement: Gathering visibility
Only users in a gathering's audience SHALL be able to see the gathering and its items. To anyone else, the gathering SHALL behave as though it does not exist.

#### Scenario: Household-audience gathering seen from another household
- **WHEN** a user in another household of the same group requests a household-audience gathering
- **THEN** the response is not found

#### Scenario: Group-audience gathering seen from another household
- **WHEN** a user in another household of the same group requests a group-audience gathering
- **THEN** the gathering and its items are returned

#### Scenario: Another group
- **WHEN** a user in a different group requests any gathering
- **THEN** the response is not found

### Requirement: Gathering list ordering
The gatherings list SHALL show every gathering the user can see. Upcoming gatherings come first, soonest first. Past gatherings follow in a separate section, collapsed by default, newest first. A gathering is past once its date has ended in its own timezone. Being past SHALL only affect ordering.

#### Scenario: Upcoming before past
- **WHEN** a user has one gathering tomorrow, one next week, and one last month
- **THEN** the list shows tomorrow, then next week, and last month in the collapsed Past section

#### Scenario: Past gatherings stay editable
- **WHEN** a gathering's date has passed
- **THEN** users can still add, claim, edit, and remove items and edit the gathering exactly as before

### Requirement: Edit and delete a gathering
The gathering's creator, or any user with household-management permission in the owning household, SHALL be able to edit a gathering's details and audience, and to delete it. Deleting a gathering SHALL permanently remove it and all its items, after the user confirms.

#### Scenario: Creator edits details
- **WHEN** the creator changes the name, date, start time, location, or description
- **THEN** the change is saved

#### Scenario: Household manager deletes another member's gathering
- **WHEN** a user with household-management permission in the owning household deletes a gathering they did not create
- **THEN** the gathering and all its items are permanently removed

#### Scenario: Other audience member attempts to edit
- **WHEN** an audience member who is not the creator and lacks household-management permission in the owning household edits or deletes the gathering
- **THEN** the request is forbidden and nothing changes

### Requirement: Narrowing the audience
Changing a gathering's audience from `group` to `household` SHALL be allowed. Any item assigned to a user outside the owning household SHALL become unassigned. Items those users added SHALL remain. Before saving, the UI SHALL warn how many items will be unassigned.

#### Scenario: Outside assignees are unassigned
- **WHEN** a group-audience gathering with two items assigned to users in another household is changed to household audience
- **THEN** those two items become unassigned and stay on the gathering

#### Scenario: UI warns before narrowing
- **WHEN** the editor selects household audience on a gathering with items assigned outside the household
- **THEN** the UI shows how many items will be unassigned before the change is saved

### Requirement: Add a gathering item
Any audience member SHALL be able to add an item. An item is either a recipe from the gathering's group or free text with a required title. Either kind can have a note. The adder is recorded. A recipe item's title is copied from the recipe's name.

#### Scenario: Add a recipe item
- **WHEN** an audience member adds a recipe from the gathering's group
- **THEN** the item is created with that recipe, the recipe's name as title, and the member as adder

#### Scenario: Add a free-text item
- **WHEN** an audience member adds an item titled "Bag of ice" with no recipe
- **THEN** the item is created as free text with that title

#### Scenario: Recipe from another group
- **WHEN** a user adds an item referencing a recipe outside the gathering's group
- **THEN** the request is rejected and no item is created

#### Scenario: Free-text item without title
- **WHEN** a user adds an item with neither a recipe nor a title
- **THEN** the request is rejected with a validation error

### Requirement: No limits or approval on items
Items SHALL appear on the gathering as soon as they are added, with no approval and no voting. A user can add any number of items, and the same recipe can appear on more than one item.

#### Scenario: Same recipe twice
- **WHEN** two audience members each add the same recipe
- **THEN** both items exist, and the UI marks them as duplicates of each other

### Requirement: Assign and claim items
Any audience member SHALL be able to assign an item to any audience member, including themselves, and to unassign any item. Assigning a user outside the audience SHALL be rejected. An item with no assignee is unclaimed.

#### Scenario: Claim an unclaimed item
- **WHEN** an audience member assigns an unclaimed item to themselves
- **THEN** the item's assignee is that member

#### Scenario: Assign another member
- **WHEN** an audience member assigns an item to another audience member
- **THEN** the item's assignee is that other member

#### Scenario: Assign someone outside the audience
- **WHEN** a user assigns an item to a user who is not in the gathering's audience
- **THEN** the request is rejected and the assignee is unchanged

### Requirement: Edit and remove an item
An item's adder, its assignee, or the gathering's creator SHALL be able to edit the item's title, note, or recipe, and to remove it. Other audience members SHALL only be able to change who it is assigned to.

#### Scenario: Assignee edits the note
- **WHEN** an item's assignee changes its note
- **THEN** the change is saved

#### Scenario: Unrelated member tries to remove an item
- **WHEN** an audience member who is not the adder, the assignee, or the gathering's creator removes the item
- **THEN** the request is forbidden and the item remains

### Requirement: Gathering detail layout
The gathering page SHALL show the items in two sections: On the Menu for unclaimed items, and Who's Making What for assigned ones. The second section groups items by assignee and is hidden while nothing is assigned. Within each section or group, items appear in the order they were added.

#### Scenario: Items grouped by assignee
- **WHEN** a gathering has one unclaimed item and two items assigned to Sam
- **THEN** the page shows the unclaimed item under On the Menu and both of Sam's items under Sam in Who's Making What

#### Scenario: Nothing assigned
- **WHEN** a gathering has items and none of them is assigned
- **THEN** the page shows them all under On the Menu and no Who's Making What section

### Requirement: Deleting a recipe removes its items
Deleting a recipe SHALL delete every gathering item that references it. The recipe delete confirmation SHALL say how many gatherings the recipe is on whenever that number is above zero.

#### Scenario: Recipe on gatherings is deleted
- **WHEN** a recipe referenced by items on two gatherings is deleted
- **THEN** those items are removed from both gatherings

#### Scenario: Delete confirmation warns
- **WHEN** a user starts deleting a recipe that is on two gatherings
- **THEN** the confirmation says the recipe is on 2 gatherings and will be removed from them

### Requirement: Removing a user
When a user is deleted or leaves the gathering's household or group, items assigned to them SHALL become unclaimed. Items they added SHALL remain and be shown as added by a former member. Gatherings they created SHALL remain, and the owning household's managers can still edit them.

#### Scenario: Assignee is deleted
- **WHEN** a user with assigned items is deleted
- **THEN** those items become unclaimed

#### Scenario: Adder is deleted
- **WHEN** a user who added items is deleted
- **THEN** the items remain and show as added by a former member

#### Scenario: Assignee moves to another household
- **WHEN** a user assigned to items on a household-audience gathering moves to another household
- **THEN** those items become unclaimed

#### Scenario: Creator is deleted
- **WHEN** the creator of a gathering is deleted
- **THEN** the gathering remains and a household manager of the owning household can still edit and delete it

### Requirement: Add gathering recipes to a shopping list
The gathering page SHALL offer an Add to shopping list action that opens the existing recipe-to-shopping-list dialog. The dialog lists the gathering's recipe items. Items assigned to the current user start checked, or every recipe item does when none is assigned to anyone. Free-text items SHALL NOT appear in the dialog.

#### Scenario: Current user's items preselected
- **WHEN** a user with two assigned recipe items opens Add to shopping list on a gathering with five recipe items and one free-text item
- **THEN** the dialog lists the five recipe items with the user's two preselected, and leaves out the free-text item

#### Scenario: Nothing assigned
- **WHEN** a user opens Add to shopping list on a gathering where no item is assigned
- **THEN** every recipe item starts checked

### Requirement: Gatherings navigation
The app's main navigation SHALL include a Gatherings entry for signed-in members of the current group, alongside Timeline and Cookbooks. It links to the gatherings list. On phones the entry SHALL be reachable from the More sheet.

#### Scenario: Desktop navigation
- **WHEN** a signed-in member views their group on desktop
- **THEN** the sidebar shows a Gatherings link to the gatherings list

#### Scenario: Phone navigation
- **WHEN** a signed-in member opens the More sheet on a phone
- **THEN** a Gatherings tile links to the gatherings list
