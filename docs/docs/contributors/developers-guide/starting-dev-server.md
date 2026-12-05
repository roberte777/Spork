# Development: Getting Started

!!! warning
    Be sure to use the [Nightly version](https://roberte777.github.io/Spork/) of the docs to ensure you're up to date with
    the latest changes.

After reading through the [Code Contributions Guide](../developers-guide/code-contributions.md) and forking the repo you can start working.

## Prerequisites

The development tools come from the Nix flake at the root of the repo. Install [Nix](https://nixos.org/download/) with flakes enabled, then enter the dev shell:

```bash
cd /path/to/project
nix develop
```

With [direnv](https://direnv.net), run `direnv allow` once and the shell loads whenever you enter the directory. Run `just` to list the development tasks.

### Installing Dependencies

Once the prerequisites are installed you can cd into the project base directory and run `just setup` to install the python and node dependencies.

=== "Linux / macOS"

    ```bash
    # Navigate To The Root Directory
    cd /path/to/project

    # Install Python and frontend dependencies
    just setup
    ```

## Postgres

There are two tasks that need to be run to run the development environment against a postgres database.

- `just services` - This will start the postgres database, and a smtp server for email testing, with [process-compose](https://github.com/F1bonacc1/process-compose).
- `just py-postgres` - This will run that backend API configured for the local postgres database.

## Starting The Server

Now you're ready to start the servers. You'll need two shells open, One for the server and one for the frontend.

=== "Linux / macOS"

    ```bash
    # Terminal #1
    just py

    # Terminal #2
    just ui
    ```

## UI Text

Spork ships in English only, but its text still lives in message files rather than in code.

### Frontend

We use the vue-i18n package. Strings are stored in json format located in [frontend/app/lang/messages](https://github.com/roberte777/Spork/tree/main/frontend/app/lang/messages).

### Backend

Strings are stored in json format located in [spork/lang/messages](https://github.com/roberte777/Spork/tree/main/spork/lang/messages).

### Quick frontend localization with VS Code

[i18n Ally for VScode](https://marketplace.visualstudio.com/items?itemName=lokalise.i18n-ally) is helpful for generating new strings to translate using Code Actions. It also has a nice feature, which shows translations in-place when editing code.

A few settings must be tweaked to make the most of its features. Some settings are stored on project level, but most of them have to be set manually in your workspace or user settings.\
We've found that the following settings work best:

```
  "i18n-ally.enabledFrameworks": ["vue"],
  "i18n-ally.extract.autoDetect": true,
  "i18n-ally.dirStructure": "auto",
  "i18n-ally.extract.targetPickingStrategy": "global-previous",
  "i18n-ally.displayLanguage": "en-US",
  "i18n-ally.keystyle": "nested",
  "i18n-ally.sourceLanguage": "en-US",
```
