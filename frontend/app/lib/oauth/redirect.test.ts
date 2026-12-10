import { describe, expect, test } from "vitest";
import { isSafeRedirect } from "./redirect";

describe("isSafeRedirect", () => {
  test.each([
    "https://claude.ai/api/mcp/auth_callback?code=abc",
    "http://localhost:3118/callback?code=abc",
    "http://127.0.0.1:8080/cb",
    "http://[::1]:8080/cb",
    "cursor://anysphere.cursor-mcp/oauth/callback?code=abc",
  ])("allows %s", (url) => {
    expect(isSafeRedirect(url)).toBe(true);
  });

  test.each([
    "javascript:alert(document.domain)//?code=abc",
    "JavaScript:alert(1)",
    " javascript:alert(1)",
    "java\tscript:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "vbscript:msgbox(1)",
    "file:///etc/passwd",
    "blob:https://spork.example.com/1234",
    "http://evil.example.com/cb?code=abc",
    "not a url",
  ])("refuses %s", (url) => {
    expect(isSafeRedirect(url)).toBe(false);
  });
});
