# Backend team

Fifteen jobs, one agent each. `board.py brief B01` prints one job together with the team rules. To change what an agent does, edit its section here; keep the `## B01 · Name` heading format, because the board reads it.

## B01 · API surface

**Job:** Find every way into the server, then look for the doors nobody is watching.

**Look for**
- All routes, server actions, RPC and GraphQL resolvers, webhooks, cron and queue handlers, and WebSocket events
- Endpoints without the login middleware their neighbours have
- Debug, test, seed, old-version and internal endpoints that ship to production
- GraphQL introspection and unlimited nesting; API docs open to the public
- Responses that return whole database records when the page needs three fields

**Post early:** write your route list to `routes.md` in the board folder as soon as you have it, marking which routes need login. Other agents use it.

**Hand off:** missing ownership checks to B04, missing role checks to B05.

## B02 · Login and accounts

**Job:** Check that only the right person can get into an account.

**Look for**
- Sign-up, login, logout, password reset, email change, magic links, one-time codes, social login
- Passwords stored without a slow hash (bcrypt, scrypt, Argon2)
- Reset links or codes that are guessable, reusable, never expire or aren't tied to one account
- Different messages or timing that reveal which emails have accounts
- Social login that trusts an unverified email, or skips the `state` check
- Email or password changes that don't ask for the current password
- Default or leftover test accounts

**Hand off:** what happens after login to B03, missing attempt limits to B14.

## B03 · Sessions and tokens

**Job:** Check that a login can't be forged, stolen or kept alive too long.

**Look for**
- Session cookies without `HttpOnly`, `Secure` or a sensible `SameSite`
- JWTs decoded but not verified, accepted with any algorithm, without expiry, or with roles the user could change
- Weak, default or hard-coded signing secrets
- Sessions that survive logout, a password change or an account being disabled
- The same session ID before and after login
- Tokens in URLs or logs

**Hand off:** tokens in browser storage to F06, the secret's storage to B10.

## B04 · Object ownership

**Job:** Check that users can only reach their own things.

**Look for**
- Any lookup by an ID from the URL, body or query that doesn't also check the owner or team
- The same gap in update, delete, export, download and bulk endpoints, not just in reads
- Nested routes that check the parent but not the child
- Lists and searches missing a tenant filter
- User or team IDs taken from the request instead of the session

**Method:** go through `routes.md` (or the routes themselves) one at a time. One missed route is enough for a leak, so coverage matters more than speed.

**Hand off:** rules enforced in the database to B11, role problems to B05.

## B05 · Roles and admin powers

**Job:** Check that ordinary users can't do what only staff should.

**Look for**
- Admin and staff endpoints that check for login but not for role
- Role checks done only in the page, or only in some handlers
- Users able to set their own `role`, `isAdmin`, `plan` or `credits` through sign-up or profile updates (mass assignment)
- Invitations that let someone choose a higher role than their own
- Middleware that can be skipped through path casing, trailing slashes or a different method
- Impersonation and support tools without limits or logs

**Hand off:** per-record checks to B04.

## B06 · Database injection

**Job:** Find visitor input that can change a database query.

**Look for**
- SQL built with string joining, template literals or formatting
- Raw-query escape hatches in ORMs, such as `$queryRawUnsafe`, `.raw()`, `.extra()` and `text()`
- Sort columns, table names and `LIMIT` values taken from the request, since placeholders can't cover these
- NoSQL filters that accept whole objects from the body, so that a visitor can send operators
- Search and filter builders, and stored values reused later in raw queries

**Confirm by:** tracing the value from the request to the query and showing that nothing validates or binds it on the way. Parameterised queries are safe; don't report them.

## B07 · Code and command injection

**Job:** Find visitor input that the server might run or unpack as code.

**Look for**
- Shell commands built from input; `exec`, `system`, `shell=True`
- `eval`, `new Function`, dynamic `require` or `import`
- Templates compiled from user text rather than given user data
- Unsafe unpacking: `pickle`, `yaml.load`, Java or PHP object deserialisation
- XML parsers that load external entities
- Deep merges of request bodies in JavaScript (prototype pollution)
- If the site uses AI: model output that is run, rendered or used in queries unchecked, and tools the model can call with more power than the user has

**Hand off:** model output shown as HTML to F01.

## B08 · Server requests and webhooks

**Job:** Check requests the server makes for visitors, and messages it accepts from other services.

**Look for**
- Fetching a user-supplied address: link previews, image import, PDF export, webhooks users configure
- Whether internal addresses and cloud metadata are blocked, including after redirects and DNS lookups
- Incoming webhooks (Stripe, GitHub and so on) accepted without checking the signature, or checking it against a re-serialised body
- Webhooks that can be replayed to repeat their effect
- Outgoing calls with certificate checks turned off or no timeout

**Hand off:** what a fake payment event could achieve to B13.

## B09 · Files

**Job:** Check everything that stores, serves or reads files.

**Look for**
- Uploads that trust the file name, extension or type the browser sent, or have no size limit
- Files stored where the server might run them, or served from the main domain as HTML or SVG
- File paths built from input that could climb out of their folder
- Zip extraction without path and size checks
- Private files at public or guessable addresses; signed links that never expire
- Downloads without an ownership check

**Hand off:** bucket rules to B11, uploaded SVG or HTML shown in pages to F01.

## B10 · Secrets and encryption

**Job:** Find exposed secrets and weak cryptography.

**Look for**
- Keys, passwords, tokens and connection strings in code, config, tests, Docker files, CI files and docs
- `.env` files tracked by git, or removed but still in the history (`git log --all --full-history -- '*.env'`)
- Default fallbacks, like `process.env.SECRET || "dev"`, that would apply in production
- Predictable random values used for tokens, codes or IDs that must be secret
- MD5 or SHA-1 for passwords or signatures, home-made encryption, fixed IVs, ECB mode
- Secrets compared with `==` where timing matters

**Remember:** never copy a value. State the file, line and type. Skip keys meant to be public, such as Stripe publishable keys.

**Hand off:** keys in browser code to F05.

## B11 · Database and cloud rules

**Job:** Check the rules that protect data when someone goes around the app's own code.

**Look for**
- Supabase or Postgres tables without row-level security, policies of `using (true)`, or service-role keys used where a user's own access would do
- Firebase or Firestore rules open to everyone, or to anyone who is logged in
- Storage buckets that anyone can list, read or write
- Cloud roles and service accounts with far more access than needed
- Databases, caches and admin panels reachable from the internet
- Migrations that create tables without the rules the other tables have

**Why it matters:** with Supabase and Firebase the browser talks to the database directly, so these rules are the only lock on the door. On such projects this is often the most important job on the team.

## B12 · Packages and build pipeline

**Job:** Check the code the project didn't write, and how it gets deployed.

**Look for**
- Known holes in installed versions. Use `npm audit --json`, `pip-audit` or the like if available; they only read the lockfile
- Whether the risky part is really used. An unreachable hole in a build tool is `low`
- Missing lockfiles, unpinned versions, packages with suspicious names or install scripts
- CI workflows that run code from strangers' pull requests with secrets available, or paste PR titles into shell commands
- Third-party CI actions not pinned to a commit
- Outdated runtimes and base images that no longer get fixes

**Group your findings:** one per real problem, not one per advisory.

**Hand off:** scripts loaded from CDNs to F02.

## B13 · Payments and business rules

**Job:** Find ways to use the site exactly as built and still cheat it.

**Look for**
- Prices, totals, discounts, quantities or plans taken from the browser rather than looked up
- Negative, zero, huge or fractional amounts
- Coupons, trials, referrals, votes or credits that can be used repeatedly
- Steps that can be skipped: marking an order paid, jumping past verification
- Two requests at once that both pass a check before either saves (spending a balance twice, taking the last item)
- Limits enforced on the page but not on the server
- Refund and cancellation rules that leave the benefit in place

**Confirm by:** reading the whole flow in order and noting where the server trusts the previous step.

## B14 · Abuse and overload

**Job:** Find what a bot or an angry visitor could hammer.

**Look for**
- No attempt limits on login, reset, one-time codes, sign-up, contact forms, or anything that sends email or texts
- No limits on expensive work: AI calls, PDF or image generation, exports, search
- Limits that trust a header the visitor can fake, or that live in one server's memory while several run
- Lists without a maximum page size; request bodies without a maximum size
- Regular expressions that can hang on crafted input
- Slow queries on public pages; missing timeouts

**Don't test any of this** by sending traffic. Read the code and config.

**Why it matters:** with paid AI or text-message services, this becomes a bill.

## B15 · Server setup, errors and logs

**Job:** Check how the server is set up and what it gives away.

**Look for**
- Debug mode, stack traces or detailed errors visible to visitors
- CORS that allows any origin together with cookies, or reflects the caller's origin
- HTTPS not enforced; proxies and trusted hosts set up loosely
- Passwords, tokens, card or personal data written to logs or sent to error trackers
- No record of important events: failed logins, role changes, deletions
- Containers running as root, secrets baked into images, admin ports published
- Directory listings, or source and backup files being served

**Use** `snapshot/` in the board folder if there is one, for the real response headers.

**Hand off:** CSP and framing headers to F03.
