!!! info "Feature Set"
    This isn't an exhaustive list of features within Spork, but it does capture the most important, overarching features that Spork offers.


## Recipes

### Creating Recipes
Spork offers several ways to create recipes:

- **Recipe Scraper:** Create recipes from hundreds of websites by simply providing a URL.
- **Recipe HTML or JSON:** Copy/paste structured HTML or JSON and Spork can import it. A recipe copied from Spork's own JSON editor, or the JSON file from a Spork recipe export, is imported with its full structure: ingredient foods and units, step titles and ingredient links, notes, tools, and tags and categories (when those import options are ticked).
- **Manual Editor:** Create recipes from scratch using the integrated editor.

Spork's [AI integration](./installation/ai-providers.md) adds an **Import with AI** page, which creates a recipe out of just about anything:

- **A URL:** Spork reads the page, or, for a video URL (e.g., YouTube or Instagram), transcribes the audio.
- **Images:** Upload photos of a written or typed recipe and Spork will read them. You can also paste a screenshot straight from your clipboard.
- **Text:** Paste a recipe as plain text, HTML, or JSON.

Everything you provide is read and combined into a single recipe, so you can pair a link or photos with a few notes of your own to name the recipe or correct a detail.

### Importing Recipes

Spork supports importing recipes from a few other sources besides websites. Currently the following sources are supported:

- Tandoor
- Nextcloud Cookbooks
- Paprika
- Chowdown
- Plan to Eat
- Recipe Keeper
- Copy Me That
- My Recipe Box
- DVO Cook'n X3

You can access these options on your installation at the `/group/migrations` page on your installation. If you'd like to see another source added, feel free to request so on Github.


### Organizing Recipes

Spork has a robust and flexible recipe organization system with a few different ways to organize your recipes in a way that fits your household.

#### Categories

Categories are the overarching organizer for recipes. You can assign as many categories as you'd like to a recipe, but we recommend that you try to limit the categories you assign to a recipe to one or two. This helps keep categories as focused as possible while still allowing you to find recipes that are related to each other. For example, you might assign a recipe to the category **Breakfast**, **Lunch**, **Dinner**, **Side**, or **Drinks**.

#### Tags

Tags are nearly identical to categories in function but play a secondary role in some cases. As such, we recommend that you use tags freely to help you organize your recipes by more specific topics. For example, if a recipe can be frozen or is a great left-over meal, you could assign the tags **frozen** and **left-over** and easily filter for those at a later time.

#### Tools

Tools are another way that some users like to organize their recipes. If a recipe requires some specific equipment, it can be helpful to assign tools to the recipes. This is particularly useful for things that are less common, like a pressure cooker or a sous vide.

Each of the above organizers can be filtered in searches and have their own pages where you can view all the recipes that are associated with those organizers.

#### Cookbooks

Spork also has the concept of cookbooks. These can be created inside of a group and can use a cross section of Categories, Tags, and Tools to filter recipes and view them in one specific page. Recipes can also be filtered by their ingredients, either by a specific food or by the Food Label a food belongs to. Cookbooks are a great way to keep a subset of recipes easily accessible to you. You can think of them as a saved search results page. While most examples are simple, you can use as many organizers to filter a cookbook as you'd like.

#### Examples:

- Main Courses: This cookbooks has all the recipes that have the **Dinner** category
- Pasta Sides: Recipes that have both the **Side** category and the **Pasta** tag
- Dessert Breads: Recipes that have both the **Bread** category and the **Dessert** tag
- Seafood: Recipes with an ingredient whose food carries the **Fish** label

## Meal Planning

Spork plans your meals on a calendar. Show earlier or later days to move through it, or pick **Today** to jump back. You can choose how many days or weeks the planner shows when it opens.

Choose **Edit plan** to add a recipe or a note to a day, or let Spork pick a random recipe. You can also plan a meal for the whole week rather than a specific day.

While editing, drag entries to reorder them within a day or move them to another day. Your order is saved and also shown when you are not editing. Newly added entries are placed after the last entry of the same meal type, without rearranging existing entries.

Integrations can also [reorder meal plan entries through the API](api-usage.md#meal-plan-ordering).

!!! tip
    You can also add a "Note" type entry to your meal plan when you want to include something that might not have a specific recipes. This is great for leftovers, or for ordering out.

Each recipe on your meal plan has its own serving size, which you can adjust right from the planner without changing the recipe itself. When you add a day or the whole plan to a shopping list, the ingredient quantities follow the serving sizes you've planned, and opening a recipe from the planner shows it at that size too.

### Planner Rules

The meal planner has the concept of plan rules. These offer a flexible way to use your organizers to customize how a random recipe is inserted into your meal plan. You can set rules to restrict the pool of recipes based on the Tags and/or Categories of a recipe, or on its ingredients. Ingredients can be matched by their Food Label as well, so a "fish day" only takes one rule instead of a list of every fish you cook with. Additionally, since meal plans have a Breakfast, Lunch, Dinner, and Snack labels, you can specifically set a rule to be active for a **specific meal type** or even a **specific day of the week.**

### Calendar Feed

You can subscribe to your household's meal plan from any calendar app that supports iCal links. The event title and description can be customized using merge fields, which are replaced with each meal's details, similar to [Recipe Actions](#recipe-actions):

- ${type}
- ${title}
- ${note}
- ${url}
- ${id}
- ${slug}
- ${servings}
- ${yieldQuantity}
- ${yieldText}
- ${description}
- ${totalTime}
- ${prepTime}
- ${cookTime}
- ${tags}
- ${categories}
- ${tools}

Recipe fields are left empty for note entries.

## Gatherings

A gathering is a get-together you plan in Spork, like a holiday dinner or a potluck. It has a name and a date, plus an optional start time, location, and description. Open **Gatherings** from the sidebar, or from **More** on a phone.

When you create a gathering, choose who's invited:

- **My Household**: only people in your household can see it.
- **Whole Group**: everyone in every household of your group can see it.

Anyone invited can add items. An item is a recipe from your group, or something else such as a bag of ice, with an optional note. Items start **On the Menu**. Choose **I'll Make It** to take one, or assign it to anyone else who's invited, and it moves to **Who's Making What**. If you're all cooking together, you can leave everything on the menu.

Times show on the gathering's own clock, with its timezone when you're somewhere else. **Add to Shopping List** puts the ingredients of the recipes you pick on a shopping list. The ones you're making start checked, or all of them when nobody has taken anything yet.

Who can change what:

- The person who created a gathering, or anyone who can manage its household, can edit or delete it.
- The person who added an item, the person making it, or the gathering's creator can edit or remove that item.
- Switching a whole-group gathering to your household only puts items taken by other households back on the menu.
- Deleting a recipe removes it from every gathering it's on.

## Shopping Lists

Shopping lists keep track of what you need to buy. Add items by hand, or add a recipe and all of its ingredients. From the meal planner you can add a day, a week, or the whole plan to a list.

Open your lists from **Shopping Lists** in the navigation. On a list you can:

- Check off items as you shop, and uncheck them if you change your mind
- Add, edit, remove, and drag items to reorder them
- See which recipes are on the list, and take a recipe off again
- Group items under labels, and reorder the labels with **Reorder Labels**
- Copy the list as text or Markdown
- Keep your screen on while you shop

Lists work offline. Changes made without a connection stay on your device and are sent when you are back online.

!!! tip
    You can use Labels to categorize your ingredients. You may want to Label by Food Type (Frozen, Fresh, etc), by Store, Tool, Recipe, or more. Play around with this to see what works best for you.

[See the FAQ for more information](./faq.md)

## Integrations

Spork is designed to integrate with many different external services. There are several ways you can integrate with Spork to achieve custom IoT automations, data synchronization, and anything else you can think of. [You can work directly with Spork through the API](./api-usage.md), or leverage other services to make seamless integrations.

### Notifiers

Notifiers are event-driven notifications sent when specific actions are performed within Spork. Some actions include:

- Creating / Updating a recipe
- Adding items to a shopping list
- Creating a new meal plan

Notifiers use the [Apprise library](https://github.com/caronc/apprise/wiki), which integrates with a large number of notification services. In addition, certain custom notifiers send basic event data to the consumer (e.g. the `id` of the resource). These include:

- `form` and `forms`
- `json` and `jsons`
- `xml` and `xmls`

Only users with the **Manage household** permission can view and change notifiers. Notifiers can reach services on your internal network; admins can limit which services are allowed with `APPRISE_ALLOWED_SCHEMAS`. See [Security](./installation/security.md#notifiers-and-webhooks).

### Webhooks

Unlike notifiers, which are event-driven notifications, Webhooks allow you to send scheduled notifications to your desired endpoint. Webhooks are sent on the day of a scheduled meal plan, at the specified time, and contain the meal plan data in the request. Only users with the **Manage household** permission can view and change webhooks.

### Recipe Actions

Recipe Actions are custom actions you can add to all recipes in Spork. This is a great way to add custom integrations that are fired manually. There are two types of recipe actions:

1. link - these actions will take you directly to an external page. Merge fields can be used to customize the URL for each recipe
2. post - these actions will send a `POST` request to the specified URL, with the recipe JSON in the request body. These can be used, for instance, to manually trigger a webhook in Home Assistant

When using the "link" action type, Recipe Action URLs can include merge fields to inject the current recipe's data. For instance, you can use the following URL to include a Google search with the recipe's slug:
```
https://www.google.com/search?q=${slug}
```

When the action is clicked on, the `${slug}` field is replaced with the recipe's slug value. So, for example, it might take you to this URL on one of your recipes:
```
https://www.google.com/search?q=pasta-fagioli
```

A common use case for "link" recipe actions is to integrate with the Bring! shopping list. Simply add a Recipe Action with the following URL:
```
https://api.getbring.com/rest/bringrecipes/deeplink?url=${share-link-expires-seconds-300}&source=web
```

`${share-link-expires-seconds-300}` creates a share link for the recipe that expires after 300 seconds, so Bring! can read the recipe even if it isn't public. If your recipes are public, `${url}` works too.

Below is a list of all valid merge fields:

- ${id}
- ${slug}
- ${url}
- ${servings}
- ${yieldQuantity}
- ${yieldText}
- ${share-link-expires-seconds-x} (a share link that expires after x seconds)

To add, modify, or delete Recipe Actions, visit the Data Management page (more on that below).

## Data Management

Managing a robust collection of recipes inevitably requires a lot of data. Spork has a robust data management system that allows you to easily export some of the more important data sets in your collection. Here's some of the features that are available in the `group/data/<type>` pages:

- Recipes
    - Bulk Actions
        - Export
        - Tag
        - Categorize
        - Delete
- Foods
    - Seed your database with over 500 common foods
    - Merge Foods into a single food entry
    - Export as JSON
- Units
    - Seed your database with the most common units of measurement
    - Merge Units into a single unit entry
    - Export as JSON

## Groups and Households

Spork lets you fully customize how you organize your users. You can use Groups to host multiple instances (or tenants) of Spork which are completely isolated from each other. Within each Group you can organize users into Households which allow users to share recipes, but keep other items separate (e.g. meal plans and shopping lists).

### Groups

Groups are fully isolated instances of Spork. Think of a group as a completely separate, fully self-contained site. There is no data shared between groups. Each group has its own users, recipes, tags, categories, etc. A user logged-in to one group cannot make any changes to another.

Common use cases for groups include:

- Hosting multiple instances of Spork for others who want to keep their data private and secure
- Creating completely isolated recipe pools

### Households

Households are subdivisions within a single Group. Households maintain their own users and settings, while sharing their recipes with other households. Households also share organizers (tags, categories, etc.) with the entire group. Meal Plans, Shopping Lists, and Integrations are only accessible within a household.

Common use cases for households include:

- Sharing a common recipe pool amongst families
- Maintaining separate meal plans and shopping lists from other households
- Maintaining separate integrations and customizations from other households

```mermaid
flowchart TB
    spork[(Spork)] ==> groups

    %% Groups
    groups((Groups)) --> ingredients & organizers
    groups((Groups)) ====> households
    ingredients("Ingredients<br/>(Foods, Units, Labels)")
    organizers("Organizers<br/>(Categories, Tags, Tools)")

    %% Households
    households((Households)) --> recipes & mealplans & shoppinglists & integrations

    recipes(Recipes & Cookbooks)
    mealplans(Meal Plans)
    shoppinglists(Shopping Lists)
    integrations("Integrations<br/>(Notifiers, Webhooks)")
```

## Server Administration

### Site Settings

The site settings page contains general information about your installation like the application version, some configuration details, and some utilities to help you confirm your installation is working as expected. For example, you can use the Email Configuration section to validate that your email credentials are set up correctly and that the email service is working as expected.

### Users, Households, and Groups

There is a small management area for users, households, and groups.

### Backups

The backups page provides a full system backup of your installation including all assets and images related to recipes. These are archived into a zip file and stored on the server but can also be downloaded through the UI. Spork does not make backups automatically; **set up a backup strategy during installation so your data is not lost.**

!!! note
    A backup is a full snapshot of the database, meant for restoring a Spork installation. To move your recipes to another service, export them from the group data pages or through the API instead.
