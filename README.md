# Descension website

The Descension realm site: a static page on GitHub Pages
(https://descension.gamingwithgoose.com) plus a small Python API on the
server PC (KANTO), exposed through a Cloudflare Tunnel at
https://api.gamingwithgoose.com.

1. `index.html` — the site. Frostbound accent, wallpaper hero, Log
   In/Register, live server status, who's online, leaderboards
   (level/honor/arena/gold), My Account (characters + change password),
   How to Play, and static realm news (edit the news cards in the HTML).
   Images are embedded in the file, so it's a single self-contained page.
   If the API is down the page still loads and shows "unavailable" states.
2. `register_api.py` — stdlib-only Python service (no installs) running
   next to the CoA server in `Extras\Register`. Start it with
   `Start Register API.bat` and leave the window open.
3. `register_config.example.json` — copy to `register_config.json` beside
   the API and edit. The live config on KANTO already exists; new keys
   have safe defaults, so it does not need replacing for updates.

## API endpoints

- `POST /register` — creates the account through the worldserver remote
  console (`account create`); the core does SRP6 hashing itself.
  RA credentials are read from `Settings/repack.json` at runtime.
  CRLF line endings are required for this fork's RA handshake.
- `POST /login` — verifies the password against the auth DB (SRP6
  salt/verifier) and returns a signed session token (7 days).
- `GET /status` — realm online (RA greeting probe), players online,
  faction split, account/character totals. Cached 30s.
- `GET /online` — online characters: name, level, class, race, faction,
  zone, guild. Cached 45s.
- `GET /leaderboard?type=level|honor|arena|gold` — top 10. Cached 60s.
- `GET /account/characters` — Bearer token; the account's characters.
- `POST /account/password` — Bearer token + current password; changes
  via RA `account set password <user> <pass> <pass>`.

Unstick / account email / vote rewards are marked "coming soon" on the
site — not implemented yet.

## Database access

The API shells out to the MySQL client bundled with the server (searched
under `../../mysql/**/mysql.exe`; override with `"mysql_exe"` in config).
Credentials are read at runtime from the generated
`Core/configs/worldserver.conf` connection strings
(`LoginDatabaseInfo` / `CharacterDatabaseInfo`), falling back to
`Settings/database.json`. The DB password is passed via the `MYSQL_PWD`
environment variable, never on the command line or in logs. If no client
or credentials are found, DB endpoints return "unavailable" JSON and
`/status` falls back to the RA probe — registration keeps working either
way. On startup the API prints which mysql client and DB configs it found.

Custom class/race IDs beyond the standard WotLK set display as
"Class N" / "Race N" until their names are added to the maps in
`register_api.py`.

## Updating

1. Pull the repo.
2. Copy the new `register_api.py` to `C:\Games\CoA Server\Extras\Register\`
   on KANTO (overwrite). The `.bat` and `register_config.json` stay as-is.
3. Close the old API window, double-click `Start Register API.bat`.
   Check the startup lines for the mysql client / DB config it found.
4. Test: site status/online/leaderboards populate, log in with a game
   account, characters show, register a throwaway account.

The page and API can update in either order: the new page degrades
gracefully against the old API (status/online/leaderboards show
unavailable, registration still works), and the old page works against
the new API.

## Notes / limits

- Passwords cannot contain spaces (RA splits command args on spaces).
  The form and API both enforce this.
- Rate limits: 5 registrations/hour/IP, 20 logins/hour/IP by default,
  plus a honeypot field on the register form. For fully public
  registration, add a captcha (e.g. Cloudflare Turnstile) later.
- The API only listens on 127.0.0.1; the tunnel is the only way in.
  Never port-forward 8765 or the RA port.
- Registration and password change require the worldserver running
  (RA lives there). Login/status/leaderboards need the database.
- A session-signing secret is generated on first login and stored in
  `.session_secret` beside the API. Deleting it logs everyone out.
- Tested on a VM against a mock RA console and mock DB layer: SRP6
  verify, login success/failure, token tamper rejection, status/online/
  leaderboard shapes, CORS, DB-down degradation, and the mysql client
  invocation. Live DB/RA behavior on KANTO is verified by the update
  test above, not from the VM.
