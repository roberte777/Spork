# Spec Delta

## ADDED Requirements

### Requirement: Protected resource metadata at the bare path
While OAuth is available, the system SHALL serve the `/mcp` protected resource metadata at `/.well-known/oauth-protected-resource` as well as at `/.well-known/oauth-protected-resource/mcp`, with the same content. While OAuth is unavailable, both SHALL respond 404.

#### Scenario: Client fetches the bare path
- **GIVEN** `BASE_URL` is `https://spork.example.com`
- **WHEN** a client requests `/.well-known/oauth-protected-resource`
- **THEN** the response is JSON naming `https://spork.example.com/mcp` as the resource and `https://spork.example.com` as its authorization server

#### Scenario: OAuth unavailable
- **GIVEN** `BASE_URL` is the default
- **WHEN** a client requests `/.well-known/oauth-protected-resource`
- **THEN** the system responds 404

### Requirement: Unknown well-known paths are not found
The system SHALL respond 404 with a JSON body to any request under `/.well-known/` it doesn't serve, whether or not OAuth is available. It SHALL never answer one with the web app's page.

#### Scenario: Client probes OpenID discovery
- **WHEN** a client requests `/.well-known/openid-configuration`
- **THEN** the system responds 404 with a JSON body, not the web app's HTML

### Requirement: Authorization responses name the issuer
The system SHALL add an `iss` parameter equal to the metadata's `issuer` to every redirect the approval page sends, on allow and on deny (RFC 9207), and SHALL advertise `authorization_response_iss_parameter_supported: true` in its authorization server metadata.

#### Scenario: User allows
- **GIVEN** `BASE_URL` is `https://spork.example.com`
- **WHEN** a user allows a client on the approval page
- **THEN** the redirect carries the code, the original `state`, and `iss=https://spork.example.com`

#### Scenario: User denies
- **WHEN** a user denies a client on the approval page
- **THEN** the redirect carries `error=access_denied`, the original `state`, and the same `iss`

#### Scenario: Metadata advertises it
- **WHEN** a client requests `/.well-known/oauth-authorization-server`
- **THEN** the response includes `authorization_response_iss_parameter_supported: true`

### Requirement: ChatGPT can register and connect
The system SHALL accept a dynamic client registration with ChatGPT's redirect URIs, `https://chatgpt.com/connector_platform_oauth_redirect` and `https://chatgpt.com/connector/oauth/<callback id>`, and complete the authorization code flow with them.

#### Scenario: ChatGPT registers
- **WHEN** a client registers with the redirect URI `https://chatgpt.com/connector_platform_oauth_redirect`
- **THEN** the system stores the client and returns its `client_id`
