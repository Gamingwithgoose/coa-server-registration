# Descension registration page

GitHub Pages can only serve static files, so the page alone cannot create
accounts. This is two pieces:

1. `index.html` — the form. Host it on GitHub Pages.
2. `register_api.py` — a small Python service (stdlib only, no installs)
   that runs on the server PC, receives the form, and creates the account
   through the worldserver remote console (`account create`). The core
   does the SRP6 password hashing itself; no database access, and RA
   credentials are read from `Settings/repack.json` at runtime.

## Setup

1. Copy `register_api.py` + `register_config.example.json` to the server PC
   (e.g. `Z:\Games\CoA Server\Extras\Register\`). Rename the config to
   `register_config.json` and edit:
   - `repack_json`: path to the server's `Settings\repack.json`
   - `allowed_origins`: your Pages origin, e.g.
     `https://gamingwithgoose.github.io`
   - `invite_code`: set one if registration is friends-only; empty = open
2. Run it: `python register_api.py` (keep it running alongside the server;
   Task Scheduler "at log on" works well).
3. Expose it over HTTPS with a tunnel — GitHub Pages is HTTPS, so the API
   must be too. Either:
   - Cloudflare Tunnel: `cloudflared tunnel --url http://127.0.0.1:8765`
     (quick tunnel URL changes each run; a named tunnel with your own
     domain is stable), or
   - Tailscale Funnel: `tailscale funnel 8765`
   Do NOT port-forward 8765 or the RA port directly.
4. In `index.html`, set `API_BASE` to the tunnel URL, then push it to your
   GitHub Pages repo.

## Notes / limits

- Passwords cannot contain spaces (RA splits command args on spaces).
  The form and API both enforce this.
- Rate limit: 5 attempts/hour/IP by default, plus a honeypot field.
  With an invite code set, that's plenty for a friends server. For fully
  public registration, add a captcha (e.g. Cloudflare Turnstile) later.
- The API only listens on 127.0.0.1; the tunnel is the only way in.
- Account creation requires the worldserver running (RA lives there).
  If it's down, the form says registration is unavailable.
- Tested against a mock RA console (create / taken / validation / invite).
  Not yet tested against the live CoA worldserver — first real test:
  register a throwaway account and log in with it.
