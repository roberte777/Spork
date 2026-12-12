# Spec Delta

## MODIFIED Requirements

### Requirement: Connect an AI assistant card
User settings SHALL show every user a Connect an AI assistant card with the `/mcp` URL, a copy button, and short instructions for adding it as a claude.ai custom connector, as a ChatGPT custom MCP server, and to Claude Code. When OAuth is unavailable, the card SHALL say why and that only API tokens will work, and SHALL leave out the claude.ai and ChatGPT instructions.

#### Scenario: OAuth available
- **GIVEN** `BASE_URL` is `https://spork.example.com`
- **WHEN** a user opens their settings
- **THEN** the card shows `https://spork.example.com/mcp` with a copy button and instructions for claude.ai, ChatGPT and Claude Code

#### Scenario: BASE_URL not set
- **GIVEN** `BASE_URL` is the default
- **WHEN** a user opens their settings
- **THEN** the card warns that claude.ai, ChatGPT and the Claude apps can't connect until an admin sets `BASE_URL` to an HTTPS address, and that API tokens still work

### Requirement: MCP documentation
The documentation site SHALL have a page explaining how to connect claude.ai, the Claude apps, ChatGPT and Claude Code, what the tools can and can't do, how food creation and delete confirmation work, and how to revoke access.

#### Scenario: Docs page exists
- **WHEN** a user opens the docs navigation
- **THEN** a page about connecting an AI assistant is listed, and the API usage page links to it

#### Scenario: ChatGPT section
- **WHEN** a user reads the AI assistants page
- **THEN** it has steps for adding Spork as a custom MCP server in ChatGPT
