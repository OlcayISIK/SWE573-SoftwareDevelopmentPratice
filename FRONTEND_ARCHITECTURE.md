# Indigenous Crafts: Frontend Architecture

## Table of Contents

1. [Overview](#overview)
2. [Technology Stack](#technology-stack)
3. [Architectural Style](#architectural-style)
4. [Project Structure](#project-structure)
5. [Layers](#layers)
6. [Routing and Pages](#routing-and-pages)
7. [State Management](#state-management)
8. [API Communication](#api-communication)
9. [Authentication](#authentication)
10. [Authorization in the UI](#authorization-in-the-ui)
11. [Map](#map)
12. [Forms and Validation](#forms-and-validation)
13. [Craft Page and Moderation](#craft-page-and-moderation)
14. [Media Uploads](#media-uploads)
15. [Notifications](#notifications)
16. [Visual Design](#visual-design)
17. [Responsive Design and Accessibility](#responsive-design-and-accessibility)
18. [Error Handling](#error-handling)
19. [Testing Strategy](#testing-strategy)
20. [Configuration](#configuration)
21. [Deployment](#deployment)
22. [Future Extensions](#future-extensions)

---

## Overview

The frontend is a single-page application (SPA) built with React. It talks to the Django REST API and presents the interactive world map, craft entries, user profiles, and the admin moderation screens.

Design goals:

- **Map first:** the map is the home page and the main way to explore crafts.
- **Usable without an account:** guests can browse everything (FR-01). Sign-in is requested only when a guest tries to publish, favorite, follow, or report.
- **Feature-based structure:** code is grouped by feature, matching the backend modules.
- **Server state in one place:** data from the API is fetched, cached, and refreshed through one library, not copied into global stores.
- **Accessible and responsive:** works on mobile and desktop (NFR-03), with a list alternative to the map for keyboard and screen reader users (NFR-05).

---

## Technology Stack

| Concern              | Technology                                        |
| -------------------- | ------------------------------------------------- |
| Language             | TypeScript                                        |
| UI library           | React 19                                          |
| Build tool           | Vite 6                                            |
| Routing              | React Router 7 (lazy routes)                      |
| Server state         | TanStack Query                                    |
| Client state         | React context (auth session only)                 |
| HTTP client          | Axios                                             |
| Forms and validation | React Hook Form + Zod                             |
| Map                  | Leaflet + react-leaflet, OpenStreetMap tiles      |
| Marker clustering    | Leaflet.markercluster                             |
| Styling              | Tailwind CSS 4                                    |
| Icons and fonts      | lucide-react; Fraunces and Inter via @fontsource  |
| Animation            | CSS animations; Motion for the sliding navigation underline |
| API types            | openapi-typescript (generated from the backend schema) |
| Testing              | Vitest + React Testing Library + MSW + axe-core   |
| End-to-end testing   | Playwright (desktop Chrome, Pixel 7)              |
| Linting and format   | ESLint (with jsx-a11y) + Prettier                 |
| Serving              | Render static site in production; Nginx in a Docker container locally and in CI |

---

## Architectural Style

The frontend is a client-rendered SPA organized by feature. Each feature folder owns its pages, components, API calls, and types, which mirrors the backend modules (`accounts`, `crafts`, `moderation`, `social`, `notifications`).

Server-side rendering (for example, Next.js) is intentionally not used. The content does not need search engine indexing for the course scope, and an SPA served as static files keeps deployment simple: a static site in production, one Nginx container locally.

---

## Project Structure

```
frontend/
├── index.html
├── vite.config.ts
├── package.json
├── .env.example
├── Dockerfile
├── nginx/
│   └── default.conf.template   # Nginx config: SPA fallback, caching, security headers
├── playwright.config.ts
├── src/
│   ├── main.tsx                # Entry point: providers and router
│   ├── app/
│   │   ├── router.tsx          # Route definitions
│   │   ├── providers.tsx       # QueryClient, AuthProvider, Toaster
│   │   ├── queryClient.ts      # TanStack Query defaults
│   │   └── layouts/            # MainLayout, AuthLayout, AdminLayout
│   ├── api/
│   │   ├── client.ts           # Axios instance, interceptors, token refresh
│   │   ├── serverStatus.ts     # Notices when the API is waking up on its free host
│   │   ├── envelope.ts         # Unwraps the backend response envelope, ApiError
│   │   ├── session.ts          # Access token in memory, refresh token in localStorage
│   │   ├── types.ts            # Shared shapes such as Paginated<T>
│   │   └── schema.d.ts         # Generated API types (openapi-typescript)
│   ├── features/
│   │   ├── auth/               # Register, login, verify email, password reset, route guards
│   │   ├── crafts/             # Map, craft list, filters, craft details, stories, craft form
│   │   ├── profiles/           # Public profile, own profile and privacy settings
│   │   ├── social/             # Favorite and follow buttons, favorites and people panels, new crafts from followed people
│   │   ├── moderation/         # Report dialogs, admin review of crafts, items, stories, and practice statuses
│   │   └── notifications/      # Notification bell and list
│   ├── components/             # Shared UI: Pagination, EmptyState, Tooltip, ConfirmDialog, Toaster, ServerWakeBanner, form fields
│   ├── lib/                    # Config, error mapping, form helpers, toasts
│   ├── styles/                 # Tailwind theme tokens and shared utilities
│   └── test/                   # Test setup, MSW server and handlers, fixtures, render helper
└── tests/
    └── e2e/                    # Playwright tests, with setup and cleanup of test data
```

Every feature folder uses the same layout:

```
features/<feature>/
├── api.ts             # Functions that call the backend
├── queries.ts         # TanStack Query hooks (useCraft, usePublishCraft, ...)
├── types.ts           # Feature types, based on the generated API types
├── schemas.ts         # Zod schemas for forms (if any; the craft form keeps its own in form/)
├── hooks/             # Feature hooks, such as useCraftFilters (if any)
├── components/        # Components used only by this feature
└── pages/             # Route-level components
```

---

## Layers

Dependencies point in one direction only:

```
pages  →  components  →  queries  →  api  →  api/client
```

| Layer      | Responsibility                                         | Must not                          |
| ---------- | ------------------------------------------------------ | --------------------------------- |
| Pages      | Read route parameters, compose components, set layout  | Call Axios directly               |
| Components | Render UI, handle user interaction                     | Call Axios directly               |
| Queries    | Caching, loading and error states, cache invalidation  | Render UI                         |
| API        | HTTP calls for one feature, map request and response types | Hold state                    |
| API client | Base URL, auth header, token refresh, envelope unwrapping | Know about features            |

Features may use shared `components` and `lib`. A feature may use another feature's exported components (for example, `crafts` shows the `FavoriteButton` from `social`, and the craft page's stories use the `ReportStoryButton` from `moderation`), but never another feature's `api.ts` directly.

---

## Routing and Pages

| Route                         | Page                          | Access          | Requirements    |
| ----------------------------- | ----------------------------- | --------------- | --------------- |
| `/`                           | Map (home)                    | Public          | FR-01, FR-07    |
| `/crafts`                     | Craft list with filters       | Public          | FR-03, FR-09    |
| `/crafts/:id`                 | Craft details                 | Public          | FR-05 to FR-08, FR-30 |
| `/crafts/new`                 | Publish a craft               | Registered user | FR-04 to FR-10  |
| `/crafts/:id/edit`            | Edit a craft                  | Author or admin | FR-10           |
| `/users/:id`                  | Public profile and their crafts | Public        | FR-19           |
| `/me`                         | Own profile                   | Registered user | FR-16           |
| `/me/settings`                | Profile and privacy settings  | Registered user | FR-17, FR-18    |
| `/me/favorites`               | Favorites                     | Registered user | FR-13           |
| `/me/notifications`           | Notifications                 | Registered user | FR-15           |
| `/register`                   | Register                      | Guest           | FR-02           |
| `/login`                      | Log in                        | Guest           | FR-02           |
| `/verify-email`               | Confirm email (link target)   | Guest           | FR-02           |
| `/password-reset`             | Request and confirm reset     | Guest           | FR-02           |
| `/admin/reports`              | Reported crafts               | Admin           | FR-11, FR-12    |
| `/admin/reports/:id`          | Review a craft report         | Admin           | FR-12           |
| `/admin/item-reports`         | Reported lookup items         | Admin           | FR-11, FR-12    |
| `/admin/item-reports/:id`     | Review an item report         | Admin           | FR-12           |
| `/admin/story-reports`        | Reported stories              | Admin           | FR-11, FR-12    |
| `/admin/story-reports/:id`    | Review a story report         | Admin           | FR-12           |
| `/admin/status-proposals`     | Reported practice statuses    | Admin           | FR-30           |
| `/admin/status-proposals/:id` | Review a reported status      | Admin           | FR-30           |
| `*`                           | Not found                     | Public          |                 |

Every page is lazy-loaded through React Router's `lazy` route option, so the map library and the admin screens are only downloaded when needed. Guest pages (`/login`, `/register`, `/verify-email`, `/password-reset`) use `AuthLayout`, the admin pages use `AdminLayout`, and every other page uses `MainLayout`.

Protected routes are wrapped in route guards:

- `RequireAuth` redirects guests to `/login` and returns them to the original page after login.
- `RequireAdmin` shows a "not authorized" page to non-admin users.

Map filters and list filters (category, craft type, culture, country, main color, practice status, search, exact search, the place searched near and its area, page) are kept in the URL query string by the `useCraftFilters` hook, so filtered views can be shared and the back button works.

---

## State Management

State is split by where it comes from:

| Kind of state       | Where it lives                    | Examples                                   |
| ------------------- | --------------------------------- | ------------------------------------------ |
| Server state        | TanStack Query cache              | Crafts, profiles, favorites, notifications |
| Session state       | `AuthContext`                     | Current user, access token, sign-in status |
| URL state           | Query string                      | Filters, search term, page number          |
| Form state          | React Hook Form                   | Craft form, settings form                  |
| Local UI state      | `useState` in the component       | Open dialogs, selected map pin             |
| Server wake status  | `api/serverStatus.ts` store       | Whether the API is waking up               |

No global store such as Redux is used. Server data is never copied into context or component state, so the cache stays the single source of truth.

After a write, the matching queries are invalidated so the UI refetches fresh data. For example, publishing a craft invalidates the map pins and the craft list. Favoriting and following use optimistic updates so the button responds immediately, and they roll back if the request fails.

---

## API Communication

### API client

`api/client.ts` creates one Axios instance with:

- `baseURL` from `VITE_API_BASE_URL` (for example, `https://api.example.com/api/v1`).
- A request interceptor that adds `Authorization: Bearer <access token>` when the user is signed in.
- A response interceptor that unwraps the envelope and handles expired tokens (see [Authentication](#authentication)).
- Tracking for the server wake notice (see below).

### Server wake notice

The backend runs on Render's free plan, which stops it after 15 minutes without traffic; the next request waits about a minute while it starts, or fails with a 502, 503, or 504 from the host, or with no answer. `api/serverStatus.ts` keeps a small store that every request reports to:

- A request still waiting after 4 seconds, with no other answer from the server meanwhile, or a request with no answer or a 502, 503, or 504 that is not in the API's own envelope, marks the server as waking. A 503 from the API itself, such as "Wikidata is not available", does not.
- While it is waking, `/health/` is asked every 5 seconds until it answers, and `ServerWakeBanner` shows "Waking up the server…", why, and how long the user has waited. Network and server error toasts wait meanwhile.
- When the server answers, the banner goes away and the queries that failed meanwhile are loaded again, so the page fills in by itself (NFR-02).

### Response envelope

The backend wraps every response:

```json
{ "success": true, "data": { }, "message": "OK" }
```

`api/envelope.ts` returns `data` on success and throws an `ApiError` (with `status`, `message`, and field `errors`) on failure. Feature code receives plain data and never handles the envelope itself.

Paginated endpoints return `items`, `total`, `page`, `pageSize`, and `totalPages` inside `data`. The shared `Paginated<T>` type (`api/types.ts`) and the `Pagination` component work with this shape; list queries keep the previous page on screen while the next one loads (`keepPreviousData`).

### Types

API types are generated from the backend OpenAPI schema (`/api/schema/`) with openapi-typescript, using `npm run generate:api`. This keeps frontend types in sync with the backend, and a backend change that breaks the frontend shows up as a type error.

---

## Authentication

### Tokens

The backend issues a short-lived access token (15 minutes) and a refresh token (7 days). Refresh tokens are rotated, and a used refresh token is blacklisted.

- **Access token:** kept in memory only (in `AuthContext`), never in `localStorage`.
- **Refresh token:** kept in `localStorage`, so the session survives a page reload.

Keeping the refresh token in `localStorage` means a cross-site scripting (XSS) bug could expose it. This is accepted for the course scope and reduced by rotation, blacklisting, a strict Content Security Policy, and never rendering user content as raw HTML. Moving the refresh token to an `httpOnly` cookie would remove this risk but needs backend changes; it is listed under [Future Extensions](#future-extensions).

### Refresh flow

1. A request returns `401` because the access token expired.
2. The response interceptor calls `/auth/token/refresh/` with the refresh token.
3. The new access and refresh tokens are saved, and the original request is retried once.
4. If the refresh fails, the session is cleared and the user is sent to `/login`.

Because each refresh token works only once, refreshing is **single-flight**: if several requests fail at the same time, only the first one calls the refresh endpoint and the others wait for its result. Without this, the second refresh call would use an already-blacklisted token and log the user out.

On page load, the app uses the stored refresh token to get a new access token, then loads the current user from `/me/`.

### Logout

Logout clears the tokens from memory and `localStorage` and clears the TanStack Query cache, so no data from the previous user remains on a shared device.

---

## Authorization in the UI

The UI hides or disables actions the user is not allowed to take, but this is only for usability. The backend enforces every permission.

| UI element                    | Shown to                  |
| ----------------------------- | ------------------------- |
| Publish button                | Signed-in users (prompts guests to sign in) |
| Favorite, follow, report      | Signed-in users (prompts guests to sign in) |
| Report a practice status      | Signed-in users other than the craft's author (prompts guests to sign in) |
| Set a practice status         | Admins                    |
| Edit and delete on a craft    | The author and admins     |
| Share a story                 | Signed-in users other than the craft's author (prompts guests to sign in) |
| Edit and delete on a story    | The writer and admins     |
| Report a story                | Signed-in users other than the writer; admins act on it directly |
| Admin menu and review queues (crafts, items, stories, practice statuses) | Admins |

The user's role is read from the `/me/` response, not decoded from the JWT, so it always matches what the backend uses.

Users must verify their email before publishing. If an unverified user opens `/crafts/new`, the page explains this and offers to resend the verification email.

---

## Map

- **Library:** Leaflet with react-leaflet and OpenStreetMap tiles. Leaflet is free, has no API key, and is enough for pins, zoom, and pan. The OpenStreetMap attribution is shown on the map, as its license requires.
- **Data:** the map loads lightweight pins from `/crafts/map/` (craft id, place id, name, category, latitude, longitude): one per place, so a craft made in several places has a pin at each. The count and the list view show each craft once. Full craft data is loaded only when a pin is opened.
- **Clustering:** nearby pins are grouped with Leaflet.markercluster, so the map stays readable and fast as the number of crafts grows (NFR-02).
- **Filters:** category, craft type (cleared when the category changes), culture, country, main color (shown as swatches), practice status, and search update the URL and refetch the pins. Categories are chips with their icon and count; the other filters open in a panel. Each list comes from `/crafts/facets/`, so it only offers values found with the other filters, with counts, for example "Türkiye (3)" after searching "kilim". A chosen value stays listed even when no results have it.
- **Search in other languages:** a search also finds crafts by other names of their categories, craft types, tools, materials, and cultures, such as "halı" for carpets, and by their narrower kinds. `AlsoMatching` lists these items under the search box ("Also matching: Carpet, Kilim") from `/crafts/search-terms/`, with a "Search only …" link that sets `exact` and matches only the words as typed.
- **Search near a place:** the user types a place; the frontend looks it up through `/geocode/search/`, moves the map to it, and filters by its `area`. The place is shown as a chip that removes the filter.
- **No results:** when the filters find nothing, the map and the lists say so, for example "No crafts match “kilim”.", with a button to clear the filters.
- **Pin details:** clicking a pin opens a preview card (photo, name, craft type, culture, and place) with a link to the craft details page, and the pin grows with a sun-colored ring until another is picked. On mobile the preview opens as a bottom sheet.
- **Picking a location:** each place in the craft form has a small map. The author types an address and pins it (the map moves to the found point), or clicks or drags the pin and the address is filled in from the point.
- **Performance:** the map component is lazy-loaded, and pin data is cached by TanStack Query so returning to the map does not refetch immediately.

---

## Forms and Validation

Forms use React Hook Form with Zod schemas.

- Zod schemas give instant feedback in the browser (required fields, lengths, file types and sizes).
- The backend validates everything again. Field errors in the error envelope (`errors`) are mapped back to the matching form fields, so server errors appear next to the right input.

The craft form follows the craft data model:

- **Basics:** name, category, craft type, and culture, each picked from a lookup list that shows each option's description; long lists can be filtered by typing. The craft types follow the chosen category, and cultures show their homeland.
- **Layout:** each part of the form is a card, with a progress sidebar that marks the part in view and the finished ones, and a sticky bar for the Publish button.
- **Adding to the lists:** each list has an "Add a new …" control that adds the item for everyone and picks it, with an optional description. A new category also gets an icon, picked from 24. Adding a name that already exists picks the existing item. `WikidataPicker` lists the Wikidata items with that name (`/wikidata/search/`), and the user can pick the one they mean, so searches find the item by its names in other languages; if Wikidata is down, the item is added without it.
- **Reporting from the form:** items other users added can be reported from the form, next to the chosen category, craft type, and culture, and on tool and material chips.
- **Item descriptions:** the chosen category, craft type, and culture are described under their lists. Tools and materials show their description in a tooltip when the pointer is over them or they have focus, both as checkboxes and once chosen.
- **Places:** one or more places (up to 10), each with its address and a "Pin address" button, which looks up the coordinates through the backend (`/geocode/search/`) and shows "Address not found." when nothing matches. Placing the pin on the map fills in the address (`/geocode/reverse/`). City and country come from the lookup. With more than one place, the author picks one as the origin or keeps "All places are equal". The craft page lists every place, marks the origin, and pins each one on its map.
- **Tools and materials:** the items typical for the chosen craft type are offered as chips, and any other item is found by typing its name, with suggestions that show each item's description, or added as a new one.
- **Parts:** optional parts (up to 10), such as a blade and a handle, each with a name, its materials, and its own tools, dimension rows, and color rows, which use the same pickers as the whole craft. The craft page lists each part with its materials, tools, measures, and color swatches.
- **Description and story:** the description says what the craft is and how it is made. The optional story says how to understand it: its history, the meaning of its motifs, who makes it, and its role in the community (FR-05). The craft page shows the story in its own section, after the description.
- **Colors:** up to 10 rows, each with a color picker, a code field, and an opacity slider. The code accepts hex (`#14a`, `#1e40af`, `#1e40af80`), `rgb()`/`rgba()`, `hsl()`/`hsla()`, and CSS color names, and the picker, code, and opacity stay in step. Colors are sent as `#rrggbb`, or `#rrggbbaa` when see-through, and shown on the craft page as swatches with their codes.
- **Attributes:** optional dimension rows (measure, amount, and unit, each measure once) and distinguishing features, stored in the backend `attributes` field (FR-07). The measures are sizes (height, width, depth, length, diameter, circumference, thickness), weight, and volume, and the unit list follows the chosen measure: mm, cm, m, in, ft for sizes; g, kg, oz, lb for weight; ml, l, fl oz for volume. The craft page shows sizes, weight, and volume as separate rows.
- **Practice status:** whether the craft is still practiced (unknown, living, endangered, no longer practiced), with an optional source such as a citation or a link (FR-30).
- **Media:** photos, video links, and documents (FR-06).

Long forms save a draft in `localStorage`, so an author does not lose their work if the page reloads. Fields added to the form later start empty when an older draft is restored.

---

## Craft Page and Moderation

### Facts card

The craft page shows a facts card with the category, craft type, culture (with its homeland), tools, materials, and place. Each one links to the list of crafts that share it (for tools and materials, a search for the name), and shows the item's description in a tooltip on hover and focus.

The shared `Tooltip` component links the text to its target with `aria-describedby`, stays open while the pointer moves onto the text, and closes with Escape.

### Practice status (FR-30)

`PracticeStatusPanel` ("Is it still practiced?") shows the status as a badge and its source with clickable links. Signed-in users other than the author open `PracticeStatusDialog` from "Report this status" (or "Suggest a status" when it is unknown), pick the status they think is right, or "Not sure, but this is wrong", and give a source or a note. Admins set the status from the same dialog with a source and a reason, and review reports under "Reported statuses", where accepting sets the craft's status and source. Craft cards show the badge, and the filters include the status. The author changes the status in the edit form.

### Stories

The craft page's Stories section (`components/detail/Stories.tsx`) is an accordion. The craft author's story (the craft's own `story` field) comes first and open; then the viewer's own story; then everyone else's, closed, each with the writer's name, the date, and a preview in its header.

- A signed-in user who is not the craft's author can share one story (up to 5,000 characters), then edit it or delete it after confirming. Guests see a prompt to log in.
- The writer and admins can edit or delete a story. Other signed-in users can report it as inaccurate, inappropriate, or disrespectful.
- Admins review reported stories under "Reported stories" and hide, remove, or dismiss them.

### Reports on crafts

Signed-in users other than the author report a craft from its page as inaccurate, inappropriate, or disrespectful. Admins work through "Reported crafts": a queue filtered by status (open, resolved, dismissed, all), and a review page with the report, the craft, and its review history, where they edit, hide, remove, or dismiss with a reason.

### Reports on list items

Items that users added to the lookup lists can be reported from the facts card, with their own reasons (duplicate, inaccurate, inappropriate). Admins review them under "Reported items": the page shows who added the item and how many crafts use it, and offers edit (the name or the description), hide, merge into another item of the same kind (confirmed first, since it moves the crafts and deletes the item), or dismiss.

---

## Media Uploads

- Photos and documents are uploaded with `multipart/form-data` to `/crafts/{id}/media/`, with a progress indicator.
- The browser checks file type and size before upload, matching the backend limits (photos: JPEG, PNG, WebP up to 5 MB; documents: PDF up to 10 MB).
- Every photo requires alt text (NFR-05). The form does not let a photo be saved without it.
- Videos are entered as links (for example, YouTube) and shown with an embedded player.
- Images are lazy-loaded and shown with fixed dimensions to avoid layout shifts.

---

## Notifications

- The notification bell shows the unread count, refreshed by polling `/me/notifications/unread-count/` every 60 seconds while the tab is visible (TanStack Query `refetchInterval`, paused in background tabs).
- Opening the notification list marks the notifications as read.
- Each type has its own text and link: a new craft from someone you follow, an update to a favorited craft, a reviewed report on a craft or a story, a new story on your craft, a new practice status on a favorited craft, and a reviewed practice status report (accepted or not). (Reviews of list-item reports send no notification.)
- The People panel also lists the crafts the people you follow added in the last three days (`/me/following/crafts/`).
- If a notification's craft was hidden or removed, the backend returns `craft` as `null`, and the UI shows the notification without a link.

---

## Visual Design

The interface follows a "Sky, Sea and Earth" direction: blues lead, and the colors of the land support them in small doses. The main colors are mist `#F3F7FA` (page background), deep sea `#0E2233` (text), ocean `#1D5C8A` (buttons and pins), lapis `#2B4A9A` (links and focus), and lagoon `#17706F` (success and the origin badge), with moss `#4C7444`, sand `#EDE3D0`, clay `#B4532F`, and sun `#E5A73A` as accents.

- **Tokens:** the colors are Tailwind theme tokens in `src/styles/index.css`. The `brand` scale is the ocean blue and `stone` a sea-slate scale, so every component follows the palette; named tokens such as `lagoon`, `moss`, `sand`, `clay`, and `amber` are used for accents. Every text pair meets WCAG AA.
- **Type:** Fraunces for headings and craft names, Inter for everything else. Both are self-hosted with `@fontsource`, since the Content Security Policy only allows our own origin.
- **Patterns:** faint contour lines (`bg-contour`) behind heroes and empty states, and a woven band (`woven-band`) under the header and above the story. Both are small inline SVGs.
- **Shared pieces:** `btn-primary`, `btn-secondary`, `btn-ghost`, `card`, `skeleton`, and `form-section` utilities; `EmptyState`, `LogoMark`, `Tooltip`, and `DescribedSelect`, a dropdown whose options show their description, with the keyboard behavior of the ARIA combobox pattern.
- **Categories:** each category has an icon, stored with the category and chosen from 24 when a user adds one, and a color for its badge and card stripe (`features/crafts/categoryStyle.ts`). Map pins are ocean-blue teardrops with the category icon inside, and clusters have a sun-colored ring.
- **Motion:** short CSS animations: pages and cards fade up (cards one after another), cards lift on hover, pins drop in, dialogs, toasts, and the pin preview slide in, and skeletons shimmer while loading. All of it stops when the system asks for reduced motion. Animations use CSS rather than JavaScript, so tests see the final state right away. The one exception is the underline under the active navigation link, which slides between links with the Motion library.

---

## Responsive Design and Accessibility

### Responsive design (NFR-03)

- Mobile-first layouts with Tailwind breakpoints.
- On mobile, the menu opens from a button, the category chips scroll sideways, the other filters open in a panel, and pin previews open as bottom sheets.

### Accessibility (NFR-05)

- **Map alternative:** an interactive map is hard to use with a keyboard or screen reader, so every map view has a "View as list" option showing the same crafts in an accessible list.
- Semantic HTML (`nav`, `main`, headings in order) and labels on every form field.
- All interactive elements are reachable and usable with the keyboard, with a visible focus outline.
- Dialogs trap focus and close with Escape.
- Text and controls meet WCAG AA color-contrast levels.
- Every image has alt text, which the upload form enforces.
- Automated checks with `eslint-plugin-jsx-a11y` and axe in tests.

---

## Error Handling

| Error                     | Handling                                                    |
| ------------------------- | ----------------------------------------------------------- |
| Field validation (`400`)  | Shown next to the matching form fields                      |
| Not signed in (`401`)     | Token refresh, then redirect to login if refresh fails      |
| Not allowed (`403`)       | "Not authorized" message                                    |
| Not found (`404`)         | Not found page (also used for hidden or removed crafts)     |
| Too many requests (`429`) | Message asking the user to wait and try again               |
| Server or network error   | Toast with a retry option, except while the server is waking up, when the wake notice is shown instead |
| Rendering error           | Error boundary per route, so one broken page does not break the app |

---

## Testing Strategy

| Level       | What is tested                                             | Tools                          |
| ----------- | ---------------------------------------------------------- | ------------------------------ |
| Unit        | Helpers, Zod schemas, envelope handling                    | Vitest                         |
| Component   | Components and pages with mocked API responses             | React Testing Library + MSW    |
| End-to-end  | Key flows against the production build in Docker: register and publish, search across far-apart places, pins for every place, report and admin hide, report and merge an added tool, report a practice status and an admin accepts it, share and report a story, mobile layout, security headers, deep links | Playwright      |

There are 296 component and unit tests (`npm test`) and 12 end-to-end tests (`npm run test:e2e`, desktop Chrome and a Pixel 7 profile). The token refresh flow, including the single-flight behavior, and the server wake notice have dedicated tests. Route guards and role-based UI (guest, registered user, admin) are tested at the component level. The end-to-end tests remove their test users and data after each run.

---

## Configuration

Configuration comes from Vite environment variables, which are built into the static files at build time.

```env
VITE_API_BASE_URL=https://api.example.com/api/v1    # default: /api/v1
VITE_MAP_TILE_URL=https://tile.openstreetmap.org/{z}/{x}/{y}.png
VITE_PROXY_TARGET=http://localhost:8000              # dev server only: where /api is proxied
```

Because these values end up in the browser, they must never contain secrets. A `.env.example` file documents the variables.

---

## Deployment

- **Build:** `npm run build` type-checks and produces static files in `dist/`.
- **Production:** a Render static site builds from `frontend/` (`npm ci && npm run build`) and publishes `dist/`, with `VITE_API_BASE_URL` pointing to the backend. Render rewrites `/*` to `/index.html` and sends the security headers: Content-Security-Policy (only our own origin, the API, the map tiles, and the YouTube and Vimeo players are allowed), X-Frame-Options, X-Content-Type-Options, Referrer-Policy, and HSTS. The GitHub Actions pipeline deploys it from `main` after every test passes.
- **Image:** multi-stage Docker build, used by Docker Compose and the end-to-end tests. The build stage uses a Node 22 image to install dependencies and build; the runtime stage is an unprivileged Nginx image that serves `dist/`.
- **Routing:** both Nginx and Render fall back to `index.html` for unknown paths, so React Router handles deep links such as `/crafts/12`.
- **Caching:** hashed asset files are cached long-term; `index.html` is not cached, so users get new releases immediately.
- **Security headers:** Nginx sets the same Content Security Policy and security headers as production, except HSTS, which only applies over HTTPS; an end-to-end test checks them.
- **Local development:** Docker Compose runs the frontend alongside the backend and database (the map at `http://localhost:5173`). With `npm run dev`, the Vite dev server proxies `/api` to the backend (`VITE_PROXY_TARGET`) to avoid CORS issues.

---

## Future Extensions

- **Refresh token in an httpOnly cookie:** removes the XSS exposure of `localStorage`, with backend changes to set and read the cookie.
- **Related crafts (FR-31):** a section on the craft page with crafts that share its culture, craft type, or materials; dropped for this release.
- **AI assistance (FR-20):** suggested descriptions and categories in the craft form, shown as suggestions the author can accept or edit.
- **Internationalization:** Turkish and English interfaces with react-i18next.
- **Real-time notifications:** replace polling with WebSockets or server-sent events if needed.
- **Offline support:** a service worker to cache recently viewed crafts.
