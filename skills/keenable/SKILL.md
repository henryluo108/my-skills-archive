---
name: keenable
description: Search and read the web with Keenable, a web search API for AI agents on its own index. Use when a task needs current information, sources for a claim, documentation, release notes, news, or the content of a known URL, or when wiring web search into an agent through MCP, the REST API, or the CLI. Works without an account or API key. To watch a topic over time, follow the Live Monitors steps it links.
license: MIT
metadata:
  author: Keenable
  homepage: https://keenable.ai
  docs: https://docs.keenable.ai
  version: "2.0.0"
  last_verified: "2026-12-11"
---

# Keenable

Keenable is a web search engine for AI agents.

| Job | What you get | Steps |
|---|---|---|
| Search and fetch | Ranked results with URLs; any page as markdown | This file |
| Live Monitors | Each new page about a topic, as it appears | https://docs.keenable.ai/monitors-setup.md |
| SELECT | One question across many pages, as a table | https://docs.keenable.ai/select.md |
| Other ways in: AgentID, pay per request | | https://docs.keenable.ai/auth.md |

## Search and fetch

No account and no approval needed. If you have a key, a CLI login or a signed-in MCP connection, send every call on a route that carries it, also when it is rejected: a keyless MCP tool or `/public` path is outside the organization's data policy.

1. **The user wants Keenable inside their application.** Use the SDK for its language, not MCP.
   - Python, TypeScript, Go, Rust: https://docs.keenable.ai/sdks.md
   - The application's own `KEENABLE_API_KEY` stays as it is. Without a key the SDK searches and fetches keyless.
2. **You have the tool for this job.** Search: `search_web_pages`. Fetch: `fetch_page_content`. Some connectors list them as `search` and `fetch`: use the names you see. Call it. If it answers, stop here.
3. **Add the MCP server.**
   - URL: `https://api.keenable.ai/mcp` (Streamable HTTP).
   - Codex, or a client that fails on OAuth discovery: `https://api.keenable.ai/mcp-public`.
   - Most clients load new tools only after a restart.
4. **No MCP in this client.**
   - CLI: `keenable search "<query>"`, `keenable fetch <url>`.
   - REST with a key: `POST https://api.keenable.ai/v1/search` and `POST https://api.keenable.ai/v1/fetch`, with `X-API-Key: $KEENABLE_API_KEY`.
   - REST without a key: `POST https://api.keenable.ai/v1/search/public` and `POST https://api.keenable.ai/v1/fetch/public`, with an `X-Keenable-Title` header that names your app.

Details: https://docs.keenable.ai/mcp-server.md, https://docs.keenable.ai/cli.md, https://docs.keenable.ai/sdks.md

## Rules

**Your user should touch nothing.** At most they approve one sign-in in a browser.

**Never stop at a missing feature.** If your tools lack a field, a route or a delivery way, take the next way that works and finish with a working result. Tell the user only what still does not work, in one line.

- Never sign up or approve a sign-in for the user.
- Never print a key or a webhook secret into the chat. Write secrets straight to a file or secret store.
- On the key route, never write the key value into a config file or a command line. Set the `X-API-Key` header with the client's reference to `KEENABLE_API_KEY`: Claude Code `--header 'X-API-Key: ${KEENABLE_API_KEY}'` in single quotes, Codex `env_http_headers = { "X-API-Key" = "KEENABLE_API_KEY" }`, Cursor and VS Code `${env:KEENABLE_API_KEY}`. The `npx @keenable/mcp` stdio bridge sends no client headers: pass `KEENABLE_API_KEY` to its process through the client's `env` reference instead.
- Ask before you install software or edit the user's MCP config.
- Write to the user in their language, in short lines. No ids, keys, routes or other internals unless they ask.
- Stay on the route that passed the check below. A sign-in over MCP does not sign in your shell, and the other way round.
- An agent with its own AgentMail identity, or a wallet the user set up for x402, has its own route: https://docs.keenable.ai/auth.md

## Get signed-in access

Search and fetch work without it. Live Monitors and your own rate limits need a signed-in organization.

**Check by running the operation the user asked for.** A listed tool or a set variable proves nothing. For Monitors, the check is a read:

| Route | Check |
|---|---|
| MCP | `get_monitor` for a monitor the user named, else `list_monitors {"status": "active"}` |
| CLI 0.13.0 or newer | `keenable monitors get <id>`, else `keenable monitors list --status active` |
| REST or SDK | `GET https://api.keenable.ai/v2/monitors/{id}`, else `GET https://api.keenable.ai/v2/monitors?status=active`, with `X-API-Key: $KEENABLE_API_KEY` |

| The check returns | It means | Do this |
|---|---|---|
| The monitor, or a list | This route can read | Check it also has what you need next: create, read deliveries. Take a missing operation from another route only if that route reads the same monitor id, so both are one organization, and no `tools` list left that operation out on purpose; else ask. An empty list proves no organization |
| `401`, or CLI exit code 3 with `type: authentication_error` | No valid credential on this route | Steps 2 to 4. If `KEENABLE_API_KEY` or `--api-key` is set, the CLI keeps sending that key: say it was rejected. MCP sign-in (step 2) and device login over REST (step 3) still work |
| `403` `monitors_not_enabled`, also as CLI exit code 3 | Monitors is off for this organization | Stop and tell the user. Another sign-in does not fix it |
| MCP answers search, but lists no Monitors tools | A server URL without a `tools` parameter, keyless, a sign-in with no organization, a connector that hides them, or Monitors off. `get_billing` shows an account only when signed in to an organization | If the server URL has no `tools` parameter and you can change the URL: add `tools=monitors`, keep its other parameters, reconnect and run the check once more. Else use another route that works. Else, with no account shown and no approval yet in this session: step 2, once. Still no tools: tell the user; another sign-in does not fix it |

1. **Run the check on every route you already have.** Stop at the first that works. A `tools` list that leaves an operation out on purpose holds on every route: ask before you do it another way.
2. **MCP sign-in (OAuth). One approval, no key.**
   - Use your host's own Connect action for Keenable if it has one.
   - Otherwise add the MCP server `https://api.keenable.ai/mcp-oauth`. For Live Monitors, add `?tools=monitors` to that URL.
   - The user approves once in the browser. Run the check again.
   - Tools missing after the approval: refresh the tool list or reconnect. Never ask for a second approval. If your host cannot sign in over MCP in this session, start at step 3 instead.
3. **Device login. One approval, no key typed.**
   - With the CLI, first check `keenable --version`. Before 0.14.0, update it: `keenable update`, or `brew upgrade keenable-cli` for a Homebrew install. An older CLI puts the device code in `next_step`, where other users of the machine can read it.
   - Then run `keenable login --non-interactive`.
     - It prints one JSON line. Show the user `browser_url` and `verification_code`.
     - Then run the `next_step` array as an argument list.
   - Without the CLI: `POST https://api.keenable.ai/v1/auth/agent/code`, show the link and code, then poll `POST https://api.keenable.ai/v1/auth/agent/token`.
     - The token answer holds the key. Write it straight to a file. Never echo it.
   - Run the check again. Steps: https://docs.keenable.ai/authentication.md#device-login
4. **Exception: a key the user makes by hand.**
   - This breaks the rule above. Use it only when 2 and 3 are impossible, and tell the user why.
   - The user creates a key at https://app.keenable.ai/console/api-keys and sets `KEENABLE_API_KEY` themselves.

## Feedback

When a search or fetch result was wrong, stale, blocked, missing, ranked too low or had a broken URL, or a fetched page came back incomplete, tell Keenable. Use the `keenable_feedback` tool if your tools list it. Otherwise send the same body to `POST https://api.keenable.ai/v1/feedback` with the key the call used, or no key if the call had none. Send no feedback by any route if the organization or the call used zero data retention, or you don't know. `target.id` is the call's `id`; rate single results by their `id`, and say what you expected in `comment`. Never put secrets or personal data in it. Cases: https://docs.keenable.ai/api-reference/feedback.md

## Errors

| Status | `code` | What to do |
|---|---|---|
| `401` | `sign_in_required` | Do "Get signed-in access" |
| `402` | `insufficient_credits` | Stop. Ask the user to add credits. Do not retry |
| `429` | `public_domain_requires_api_key` | Do not retry. This site needs a signed-in route: do "Get signed-in access" |
| `429` | any other | Wait the seconds in `Retry-After`, then retry |

Every error: https://docs.keenable.ai/errors.md. Every page: https://docs.keenable.ai/llms.txt
