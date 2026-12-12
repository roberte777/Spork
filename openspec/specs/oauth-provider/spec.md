# oauth-provider Specification

## Purpose

Lets MCP clients that can only sign in with OAuth, such as claude.ai and the Claude phone app, get access to a user's Spork data after that user approves them, and lets users see and revoke that access.

## Requirements

### Requirement: Authorization server metadata
The system SHALL publish OAuth 2.0 authorization server metadata (RFC 8414) and protected resource metadata for `/mcp` (RFC 9728). Both SHALL use `BASE_URL` as the issuer and resource origin, and SHALL advertise the authorization, token, registration and revocation endpoints, the `S256` PKCE method, and the single `spork` scope.

#### Scenario: Client discovers the authorization server
- **GIVEN** `BASE_URL` is `https://spork.example.com`
- **WHEN** a client requests `/.well-known/oauth-protected-resource/mcp`
- **THEN** the response names `https://spork.example.com/mcp` as the resource and `https://spork.example.com` as its authorization server

#### Scenario: Client reads authorization server metadata
- **WHEN** a client requests `/.well-known/oauth-authorization-server`
- **THEN** the response lists the authorization, token, registration and revocation endpoints under `https://spork.example.com`, `S256` as the only code challenge method, and `spork` as the only scope

### Requirement: OAuth availability depends on BASE_URL
The OAuth endpoints and metadata SHALL be available only when `BASE_URL` is set to a non-default value that uses HTTPS, or points to `localhost`. Otherwise they SHALL respond 404, and `/mcp` SHALL still accept API tokens.

#### Scenario: BASE_URL left at its default
- **GIVEN** `BASE_URL` is `http://localhost:8080`, the default
- **WHEN** a client requests `/.well-known/oauth-authorization-server`
- **THEN** the system responds 404

#### Scenario: BASE_URL over plain HTTP on a LAN address
- **GIVEN** `BASE_URL` is `http://192.168.1.10:9000`
- **WHEN** a client requests the registration endpoint
- **THEN** the system responds 404
- **AND** a request to `/mcp` with a valid API token still succeeds

### Requirement: Dynamic client registration
The system SHALL accept dynamic client registration (RFC 7591) from any caller without authentication. A registration SHALL grant no access to any user's data until a user approves the client.

#### Scenario: Client registers itself
- **WHEN** a client posts a registration with a client name and redirect URIs
- **THEN** the system stores the client and returns its `client_id`

#### Scenario: Registered client has not been approved
- **GIVEN** a registered client no user has approved
- **WHEN** it calls the token endpoint with a made-up authorization code
- **THEN** the system rejects the request with `invalid_grant`

### Requirement: Registration is limited
The system SHALL refuse a registration whose redirect URIs it would not send a browser to, so only HTTPS, HTTP to a loopback host, or an app's own scheme are allowed, never a fragment, and never a scheme the browser runs on the page, like `javascript:` or `data:`. It SHALL cap a client's name length, number and length of redirect URIs, and metadata size. It SHALL refuse registrations from an address past 20 in an hour, and SHALL refuse all registrations while 1000 clients wait for approval.

#### Scenario: Script redirect URI
- **WHEN** a client registers with the redirect URI `javascript:alert(document.domain)//`
- **THEN** the system rejects it with `invalid_redirect_uri` and stores nothing

#### Scenario: Plain HTTP to another host
- **WHEN** a client registers with the redirect URI `http://evil.example.com/callback`
- **THEN** the system rejects it with `invalid_redirect_uri`

#### Scenario: Loopback and app redirect URIs
- **WHEN** a client registers with `http://localhost:3118/callback` or `cursor://anysphere.cursor-mcp/oauth/callback`
- **THEN** the system stores the client

#### Scenario: Too many registrations from one address
- **GIVEN** an address that registered 20 clients this hour
- **WHEN** it registers another
- **THEN** the system responds 429 with `Retry-After`

### Requirement: Unapproved clients expire
A registered client that no user has approved within 24 hours of registration SHALL be deleted.

#### Scenario: Registration left unapproved
- **GIVEN** a client registered 25 hours ago and never approved by any user
- **WHEN** the daily cleanup runs
- **THEN** the client no longer exists

#### Scenario: Approved client is kept
- **GIVEN** a client registered 25 hours ago that one user approved
- **WHEN** the daily cleanup runs
- **THEN** the client still exists

### Requirement: Authorization requires PKCE and a registered redirect URI
The authorization endpoint SHALL require a PKCE `S256` code challenge, and SHALL only redirect to a URI the client registered. A request that fails either check SHALL NOT redirect to the supplied URI.

#### Scenario: Missing code challenge
- **WHEN** a client starts authorization without a `code_challenge`
- **THEN** the system rejects the request and issues no code

#### Scenario: Unregistered redirect URI
- **WHEN** a client starts authorization with a `redirect_uri` it did not register
- **THEN** the system shows an error page and does not redirect

### Requirement: User approves or denies a client
Before issuing an authorization code, the system SHALL show the signed-in user an approval page naming the client and the host of its redirect URI, with Allow and Deny. Signed-out users SHALL go through the normal login (password or OIDC) first and then return to the approval page.

#### Scenario: Signed-in user allows
- **GIVEN** a signed-in user on the approval page for client "Claude"
- **WHEN** the user clicks Allow
- **THEN** the browser is redirected to the client's redirect URI with an authorization code and the original `state`

#### Scenario: User denies
- **WHEN** the user clicks Deny on the approval page
- **THEN** the browser is redirected to the client's redirect URI with `error=access_denied` and the original `state`, and no code is issued

#### Scenario: Approval page inside another site
- **WHEN** another site loads the approval page in a frame
- **THEN** the browser refuses to show it, because the page is served with `frame-ancestors 'none'` and `X-Frame-Options: DENY`, and the page itself offers no Allow or Deny inside a frame

#### Scenario: Unsafe redirect returned to the page
- **WHEN** the approval page receives a redirect URL with a script scheme
- **THEN** it does not navigate and shows an error

#### Scenario: Signed-out user
- **GIVEN** a user who is not signed in
- **WHEN** a client sends them to the authorization endpoint
- **THEN** they see the login page, and after signing in with a password or OIDC they land on the approval page for that request

### Requirement: Authorization codes are single-use and short-lived
An authorization code SHALL be bound to the client, redirect URI, PKCE challenge and approving user, SHALL expire 10 minutes after issue, and SHALL be exchangeable only once.

#### Scenario: Code exchanged with the right verifier
- **WHEN** the client exchanges a fresh code with the matching `code_verifier`
- **THEN** the system returns an access token, a refresh token, and the `spork` scope

#### Scenario: Code reused
- **GIVEN** a code that was already exchanged
- **WHEN** the client tries to exchange it again
- **THEN** the system rejects it with `invalid_grant`

#### Scenario: Wrong verifier
- **WHEN** the client exchanges a code with a `code_verifier` that does not match the challenge
- **THEN** the system rejects it with `invalid_grant`

### Requirement: Token lifetimes and refresh rotation
Access tokens SHALL expire 1 hour after issue. A refresh token SHALL be single-use: exchanging it SHALL return a new access token and a new refresh token and invalidate the old refresh token. A refresh token unused for 90 days SHALL expire. A consumed refresh token presented more than 30 seconds after it was exchanged SHALL revoke every code and token under its grant (RFC 9700 section 4.14.2), keeping the grant.

#### Scenario: Access token expires
- **GIVEN** an access token issued 61 minutes ago
- **WHEN** the client calls `/mcp` with it
- **THEN** the system responds 401

#### Scenario: Refresh rotates the token
- **WHEN** the client exchanges a valid refresh token
- **THEN** it receives a new access token and a new refresh token
- **AND** exchanging the old refresh token again fails with `invalid_grant`

#### Scenario: Refresh token reused
- **GIVEN** a refresh token exchanged 5 minutes ago
- **WHEN** anyone exchanges it again
- **THEN** the system rejects it with `invalid_grant`
- **AND** the access and refresh tokens issued in its place stop working

#### Scenario: Refresh token reused at once
- **GIVEN** a refresh token exchanged 10 seconds ago
- **WHEN** the client exchanges it again
- **THEN** the system rejects it with `invalid_grant` and the tokens issued in its place keep working

#### Scenario: Idle refresh token
- **GIVEN** a refresh token last used 91 days ago
- **WHEN** the client exchanges it
- **THEN** the system rejects it with `invalid_grant`

### Requirement: Tokens are stored hashed
The system SHALL store only hashes of access tokens, refresh tokens and authorization codes, never the raw values.

#### Scenario: Database contents
- **GIVEN** a client that has exchanged a code for tokens
- **WHEN** the token tables are read directly
- **THEN** neither the issued access token nor the refresh token appears in them

### Requirement: Connected apps list
Each user SHALL be able to see the OAuth clients they have approved, with each client's name, when they approved it, and when it last used Spork, and SHALL be able to revoke any of them. Revoking SHALL invalidate every access and refresh token that client holds for that user immediately.

#### Scenario: User views connected apps
- **GIVEN** a user who approved "Claude" yesterday and used it an hour ago
- **WHEN** the user opens Connected apps
- **THEN** "Claude" is listed with its approval date and a last-used time of about an hour ago

#### Scenario: User revokes a client
- **WHEN** the user clicks Revoke on "Claude" and confirms
- **THEN** "Claude" is removed from the list
- **AND** the next `/mcp` request with any of its tokens responds 401

#### Scenario: Users only see their own apps
- **GIVEN** two users in the same household who each approved a client
- **WHEN** one of them opens Connected apps
- **THEN** only their own client is listed

### Requirement: Token revocation endpoint
The system SHALL support token revocation (RFC 7009). Revoking a refresh token SHALL also invalidate the access tokens issued from it.

#### Scenario: Client revokes its refresh token
- **WHEN** a client posts its refresh token to the revocation endpoint
- **THEN** that refresh token and the access tokens issued from it stop working

### Requirement: Password change revokes OAuth grants
When a user changes their password, the system SHALL revoke every OAuth access and refresh token that user holds.

#### Scenario: Password changed
- **GIVEN** a user with an approved client holding valid tokens
- **WHEN** the user changes their password
- **THEN** the client's next `/mcp` request responds 401 and its refresh token is rejected
