/**
 * Schemes that would run code or open local content on Spork's page instead of handing the browser to an app.
 * Mirrors BLOCKED_REDIRECT_SCHEMES in spork/mcp_server/oauth/service.py.
 */
const BLOCKED_PROTOCOLS = new Set(["javascript:", "data:", "vbscript:", "file:", "blob:", "about:", "filesystem:"]);
const LOOPBACK_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]"]);

/**
 * Whether the approval page may send the browser to `url`: HTTPS, HTTP to this machine, or an app's own scheme,
 * as the server allows for redirect URIs.
 */
export function isSafeRedirect(url: string): boolean {
  let parsed: URL;
  try {
    parsed = new URL(url);
  }
  catch {
    return false;
  }

  if (BLOCKED_PROTOCOLS.has(parsed.protocol)) {
    return false;
  }
  if (parsed.protocol === "http:") {
    return LOOPBACK_HOSTS.has(parsed.hostname);
  }
  return true;
}
