# About The Project

Spork is a self-hosted recipe manager, meal planner, and shopping list with a REST API backend and a Vue frontend. Add a recipe by pasting its URL and Spork imports the details, or type a family recipe into the editor. Other apps can work with your data through the API.

Spork is a fork of [Mealie](https://github.com/mealie-recipes/mealie). It is English only.

## Key Features

- 🔍 Search recipes by keyword or "quoted phrase". With a Postgres database, search also forgives typos ("brocolli" finds "broccoli").
- 🏷️ Organize recipes with categories, tags, tools, and cookbooks
- 🕸 Import recipes from around the web by URL
- 🤖 Optionally import recipes from photos, videos, or pasted text with an [AI provider](./installation/ai-providers.md)
- 📆 Plan meals on a calendar
- 🛒 Build shopping lists from your recipes and meal plan
- 🏠 Split users into households that share recipes but keep their own meal plans and lists
- 📱 Install it as a Progressive Web App
- 🐳 Deploy it with Docker
- ➕ Plus:
  - A REST API with interactive docs from [FastAPI](https://fastapi.tiangolo.com/)
    - Custom key/value pairs on recipes
    - Scheduled webhooks and event notifiers
  - A raw JSON recipe editor
  - Import from other apps:
    - Chowdown
    - Nextcloud Cookbook
    - Copy Me That
    - Paprika
    - Plan to Eat
    - Recipe Keeper
    - My Recipe Box
    - Tandoor Recipes
    - DVO Cook'n X3
  - Random meal plan picks, narrowed by rules you set

## FAQ

See the [Frequently Asked Questions page](./faq.md)

## Built With

- [Nuxt](https://nuxt.com/) and [Vue.js](https://vuejs.org/)
- [Vuetify](https://vuetifyjs.com/en/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Docker](https://www.docker.com/)

## Contributing

Contributions are welcome. See the [Contributors Guide](../../contributors/non-coders.md) to get started.
