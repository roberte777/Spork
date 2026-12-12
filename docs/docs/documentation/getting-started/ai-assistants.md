# AI Assistants

Spork has a built-in [MCP](https://modelcontextprotocol.io) server, so an AI assistant such as Claude or ChatGPT can search your recipes, write new ones, plan meals, and fill your shopping lists. The assistant acts as you: it sees what you see in Spork and can change what you can change, inside your own group and household.

You'll find your server's address on your profile page, under **Connect an AI Assistant**. It's your Spork address followed by `/mcp`, for example `https://spork.example.com/mcp`.

## Before you start

claude.ai, the Claude desktop and phone apps, and ChatGPT sign in to Spork with OAuth, the same "sign in and allow" flow you've seen on other sites. For that to work:

- An admin must set [`BASE_URL`](installation/backend-config.md) to your Spork address, and it must start with `https://`, or `http://localhost` for an assistant on the same machine.
- Spork must be served at the root of its address, like `https://spork.example.com`, not under a path like `https://example.com/spork`.

If your server doesn't meet these, the **Connect an AI Assistant** card says so. You can still connect clients that take an [API token](api-usage.md#getting-a-token), such as Claude Code.

## Connecting an assistant

### claude.ai and the Claude apps

1. In Claude, open **Settings**, then **Connectors**, and choose **Add custom connector**.
2. Name it Spork, paste your server address, and choose **Add**.
3. Choose **Connect**. Claude opens Spork, where you sign in if you need to and choose **Allow**.

A connector you add on claude.ai also works in the Claude desktop and phone apps.

### ChatGPT

1. On [chatgpt.com](https://chatgpt.com), open **Plugins**, select the plus button, and choose **Add custom MCP server**.
2. Name it Spork, paste your server address, and choose **OAuth** for authentication.
3. Confirm the warning and choose **Create as a plugin**.
4. When ChatGPT asks you to connect, it opens Spork, where you sign in if you need to and choose **Allow**.

To use Spork in a chat, type `@` and choose it. ChatGPT asks before it runs a tool that changes something, such as creating a recipe or adding to a shopping list. In a ChatGPT workspace, an admin may need to allow custom MCP servers first. See OpenAI's [guide to custom MCP servers](https://developers.openai.com/api/docs/guides/developer-mode) for more.

### Claude Code

Run this in a terminal, with your server address:

```bash
claude mcp add --transport http spork https://spork.example.com/mcp
```

Then type `/mcp` in Claude Code, choose **spork**, and sign in to Spork in the browser window that opens.

To use an API token instead, create one on the **API Tokens** page (turn on **Show advanced features** in your user settings to see it) and pass it as a header:

```bash
claude mcp add --transport http spork https://spork.example.com/mcp \
  --header "Authorization: Bearer <token>"
```

### Other assistants

Any MCP client that supports streamable HTTP can connect to the same address, either by signing in with OAuth or by sending an API token as an `Authorization: Bearer` header.

## What an assistant can do

| Area | Tools |
| --- | --- |
| Recipes | Search recipes, read a recipe, create, update and delete recipes, import a recipe from a web page, set a recipe's image from a link |
| Organizers | List tags, categories, tools and cookbooks; search foods and units |
| Meal plans | Read a date range; add, change, move and remove entries, either a recipe or a note like "Leftovers" |
| Shopping lists | List and read shopping lists; add items; add a recipe's ingredients, scaled up or down; check items off; remove items; delete a list |

An assistant can't:

- Manage users, groups or households, or change any settings
- Read or write comments or ratings
- Suggest random meals from your meal plan rules
- Upload images. It can set a recipe's image from a link to a picture on the web.

### Ingredients and new foods

An assistant writes each ingredient as a quantity, unit, food and note, like "2 cloves garlic, minced". Every food and unit has to match one Spork already knows. If one doesn't, nothing is saved, and the assistant gets the closest names Spork knows so it can pick one, or ask you.

An assistant only adds a new food or unit to Spork when it asks to by name, and only if nothing similar already exists. When it does, it tells you which foods and units it added. Items added to a shopping list never create new foods.

### Importing a recipe

When an assistant imports a recipe from a web page, Spork links each ingredient to one of your foods and units, but only where the names match exactly. The rest stay as plain text, and the assistant is told to finish them with you, asking before it adds a new food or unit. A page you've already imported is refused unless you tell the assistant you want a second copy.

### Editing a recipe

An assistant changes only the parts of a recipe it names: one ingredient's amount, one step's text, a tag. Everything else stays as it is, including step timers, links between steps and ingredients, and ingredient substitutions. If you edit the recipe in Spork after the assistant read it, its change is refused and it has to read the recipe again, so it can't overwrite your edit.

When an assistant rewrites a step that has a timer but leaves the timer alone, it's told the timer may no longer match, and should mention it to you.

### Deleting asks first

Deleting a recipe, removing a meal plan entry, removing shopping list items, and deleting a shopping list all need a confirmation. Spork tells the assistant to ask you before it confirms, and deletes nothing until it does.

An assistant can only delete recipes you own, even if you're an admin.

### Seeing what an assistant changed

When an assistant creates, imports or updates a recipe, the recipe's timeline says so, for example "Jane created this via Claude". The name after "via" is the connected app, or the API token's name.

## Revoking access

- **Apps that signed in with OAuth**, such as claude.ai or ChatGPT: open your profile, then **Connected Apps**, and choose **Revoke**. The app is signed out straight away.
- **API tokens**: delete the token on the **API Tokens** page.

Changing your password also signs out every connected app. They stay in **Connected Apps**, and you can sign in again from the app to reconnect.
