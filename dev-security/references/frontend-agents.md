# Frontend team

Fifteen jobs, one agent each. F01 to F09 look for security risks, and F10 to F15 look for glitches. `board.py brief F01` prints one job together with the team rules. To change what an agent does, edit its section here; keep the `## F01 · Name` heading format, because the board reads it.

## F01 · Script injection (XSS)

**Job:** Find places where one person's text could run as code in another person's browser.

**Look for**
- `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, jQuery `.html()`
- Framework escape hatches: `dangerouslySetInnerHTML`, `v-html`, `{@html}`, `bypassSecurityTrust...`
- Markdown, rich text and comments shown without a sanitiser, or sanitised and then changed again
- User values placed in `href`, `src`, `style`, inline scripts, or JSON embedded in the page
- Values from the address bar, `postMessage` or storage written into the page

**Confirm by:** tracing where the text comes from and who sees it. Frameworks escape normal `{value}` output, so don't report that.

**Hand off:** server-side templates to B07.

## F02 · Third-party code

**Job:** Check the code from other companies that runs on the user's pages.

**Look for**
- CDN scripts without `integrity`, or pointing at "latest"
- Scripts from domains that are dead, unknown or no longer needed
- Tag managers, chat widgets and ads on login, checkout or account pages
- Browser packages with known holes that this site really uses
- Embedded iframes without a `sandbox` or with too many permissions

**Hand off:** server packages to B12, what trackers collect to F09.

## F03 · Browser protections

**Job:** Check the settings that tell browsers to protect visitors.

**Look for**
- Content-Security-Policy: missing, or weakened by `unsafe-inline`, `unsafe-eval` or wildcards
- Pages with sensitive buttons that other sites can frame (clickjacking)
- Missing HSTS, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`
- Where headers get set (framework config, proxy, host) and pages that miss out
- `http://` resources on `https://` pages

**Rate honestly:** a missing header is usually `low`. Rate it higher only if it opens a path you can describe. Put related headers in one finding.

## F04 · Cross-site requests

**Job:** Check whether another website could act as a logged-in visitor.

**Look for**
- State-changing requests that rely on cookies without a CSRF token or `SameSite`
- GET links that change something: logout, delete, unsubscribe, confirm
- `postMessage` listeners that don't check the sender; messages sent to `"*"`
- WebSocket connections that accept any origin
- Login and account-linking flows another site could start

**Hand off:** CORS settings to B15, cookie settings to B03.

## F05 · Leaked keys and source

**Job:** Find anything shipped to the browser that should have stayed on the server.

**Look for**
- Secret keys in browser code: AI providers, Stripe secret keys, Supabase service role, cloud keys
- Variables that get published because of their prefix: `NEXT_PUBLIC_`, `VITE_`, `REACT_APP_`
- Server-only modules imported by browser components
- Source maps in production; comments with internal addresses, names or to-dos
- Page data (`__NEXT_DATA__`, loader results) containing more fields than the page shows
- Unreleased features or admin addresses in the bundle

**Skip** keys designed to be public (Stripe publishable, Firebase web config, Supabase anon), but hand the database rules behind them to B11.

## F06 · Browser storage and caching

**Job:** Check what the site leaves behind on the visitor's device.

**Look for**
- Login tokens or personal data in `localStorage`, `sessionStorage` or IndexedDB
- Data that stays after logout, or shows to the next person on a shared computer
- Service workers that cache private pages or never update
- Private pages missing `Cache-Control: no-store`, or cached by a CDN for everyone
- Stored data read back and trusted without checking
- Sensitive fields that browsers may autofill or remember wrongly

**Hand off:** token lifetime to B03.

## F07 · Checks only in the browser

**Job:** List every rule the page enforces, so the backend team can check that the server does too.

**Look for**
- Buttons, pages and menus hidden by role or plan
- Route guards that redirect after private data has already loaded
- Validation, prices, totals, limits and quantities worked out in the page
- Hidden or disabled fields whose values get sent
- Feature flags and paywalls decided in the browser

**You are the bridge between the teams.** Check the server side of each one if you can find it; otherwise hand it off: roles to B05, ownership to B04, money and limits to B13. Post it as a finding yourself only once you have seen that the server doesn't check.

## F08 · Links and redirects

**Job:** Find links that could be used to send visitors somewhere bad.

**Look for**
- `next`, `returnTo`, `redirect` or `url` parameters followed without a list of allowed places
- Checks that can be fooled: `startsWith("/")` also allows `//other-site.com`, `includes("mysite.com")` allows `mysite.com.other.com`
- User links that allow `javascript:` or `data:` addresses
- Redirects after login or payment that carry tokens along
- Links to domains or social accounts that have lapsed and that someone else could register

**Hand off:** redirects inside social login to B02.

## F09 · Privacy leaks

**Job:** Find personal data going where visitors wouldn't expect.

**Look for**
- Emails, names, tokens or IDs in page addresses, page titles or referrers
- Analytics, ads and session-replay tools that receive form contents or personal data
- Trackers that start before consent, where the site shows a consent banner
- Error reports that include user data
- Profile or listing responses with more than the page shows: emails, phone numbers, exact locations
- Photos that keep their location data

**Stay factual:** say what is sent and where. Whether it breaks a law is for the owner's adviser.

**Hand off:** server logs to B15.

## F10 · Forms

**Job:** Find forms that fail, confuse or lose what people typed.

**Look for**
- Browser and server rules that disagree, so that valid input fails or bad input is accepted
- Real-world values that break: apostrophes, accents, emoji, long names, plus signs in emails, spaces at the ends, pasted text, phone numbers from other countries
- Errors that don't appear, appear on the wrong field, or wipe the form
- Dates and numbers that go wrong across time zones and number formats
- Wrong input types on phones; labels missing; Enter doing nothing or the wrong thing
- File inputs that don't say why a file was refused

**Hand off:** missing server validation that matters for security to B06 or B13.

## F11 · State and timing

**Job:** Find bugs that depend on the order in which things happen.

**Look for**
- Buttons that can be pressed twice, sending two orders or two messages
- Slow responses overwriting newer ones, as in search-as-you-type
- Effects with missing or wrong dependencies, stale values, endless loops
- Updates after a component is gone; timers and listeners never cleaned up
- Screens that stay out of date after a save, or across two tabs
- Optimistic updates that aren't undone when the save fails
- Logging in as someone else while the previous person's data is still on screen

**Hand off:** double submits that cost money to B13.

## F12 · Errors and empty states

**Job:** Find what visitors see when something goes wrong.

**Look for**
- Requests with no error handling, or with a `catch` that hides the problem
- Not checking `response.ok` before using the result
- Crashes on missing data: empty lists, null fields, deleted records, brand-new accounts
- A whole page going blank because one part failed (no error boundary)
- Loading states that never end; no way to retry
- What happens when offline, when the login expires mid-task, or on 403, 404, 429 and 500 responses
- Raw technical errors shown to visitors

**Hand off:** errors that reveal internals to B15.

## F13 · Pages and navigation

**Job:** Find dead ends and pages that don't load properly.

**Look for**
- Links to pages that don't exist; missing images, fonts and icons, including wrong letter case, which breaks on Linux servers
- Refreshing or sharing a deep link that then fails
- Back button problems, lost scroll position, filters that vanish
- Server and browser rendering different things (hydration errors): dates, random values, `window` checks
- Missing 404 page; redirect loops
- Leftover placeholder text, test pages and `localhost` addresses

**Method:** list the routes that exist and the links that are used, then compare the two.

## F14 · Layout, devices and accessibility

**Job:** Find where the site breaks for some screens, browsers or people.

**Look for**
- Fixed widths, overflow and overlapping elements on small phones and large text sizes
- Menus, pop-ups and sticky bars that cover content or trap scrolling; `100vh` problems on phones
- Features that some current browsers lack, with no fallback
- Things that can't be reached or used by keyboard; pop-ups that lose focus
- Images without descriptions, icon buttons without names, weak contrast, colour as the only signal
- Hover-only controls on touch screens
- Dark mode with unreadable parts

**If you can render the site locally,** look at it at 375 and 1280 pixels wide. If not, say that you judged from the code.

## F15 · Speed and memory

**Job:** Find what makes the site slow or makes it bog down.

**Look for**
- Very large bundles; whole libraries imported for one function; heavy pages not split up
- Huge or unsized images, which also make the layout jump
- The same data fetched repeatedly, requests that wait on each other for no reason, one request per list item
- Long lists drawn in full; expensive work repeated on every render
- Listeners, timers, sockets and observers that pile up as people move around
- Scripts and fonts that hold up the first view

**Show numbers where you can:** file sizes, request counts, list lengths. "Might be slow" isn't a finding.

**Hand off:** slow public endpoints to B14.
