# Third-Party Software and Licenses

Indigenous Crafts is released under the MIT License (see [LICENSE](../LICENSE)). It is built on the open source software, services, data, and media listed here, which I declare for the honor code. Versions are the ones installed for the pre-release v0.9 (4 December 2026); each package's own license file is in its distribution.

No code was copied from other projects. The AI tool used in the project is described in [AI_USAGE.md](AI_USAGE.md).

## Backend (Python)

| Software | Version | License | Used for |
|---|---|---|---|
| Django | 5.2.18 | BSD-3-Clause | Web framework |
| Django REST framework | 3.18.2 | BSD-3-Clause | REST API |
| djangorestframework-simplejwt | 5.5.1 | MIT | JWT authentication |
| drf-spectacular | 0.30.0 | BSD-3-Clause | OpenAPI schema and Swagger UI |
| django-environ | 0.14.0 | MIT | Settings from environment variables |
| django-cors-headers | 4.9.0 | MIT | CORS headers |
| psycopg (binary) | 3.3.6 | LGPL-3.0-only | PostgreSQL driver (used unmodified, as a library) |
| argon2-cffi | 25.1.0 | MIT | Password hashing |
| WhiteNoise | 6.12.0 | MIT | Static files |
| Gunicorn | 26.2.0 | MIT | Application server |
| Pillow | 12.3.0 | MIT-CMU | Image checks on upload |
| pytest | 9.1.1 | MIT | Tests (development only) |
| pytest-django | 4.14.0 | BSD-3-Clause | Tests (development only) |
| factory_boy | 3.3.3 | MIT | Test data (development only) |
| coverage.py | 7.16.2 | Apache-2.0 | Test coverage (development only) |
| Ruff | 0.16.10 | MIT | Lint and format (development only) |
| import-linter | 2.15 | BSD-2-Clause | Module boundaries (development only) |

## Frontend (JavaScript and TypeScript)

| Software | Version | License | Used for |
|---|---|---|---|
| React, React DOM | 19.3.0 | MIT | User interface |
| React Router | 7.18.4 | MIT | Routing |
| TanStack Query | 5.104.1 | MIT | Server state |
| Axios | 1.20.0 | MIT | HTTP client |
| React Hook Form | 7.89.0 | MIT | Forms |
| @hookform/resolvers | 3.10.0 | MIT | Form validation with Zod |
| Zod | 3.25.76 | MIT | Validation schemas |
| Leaflet | 1.9.4 | BSD-2-Clause | Maps |
| Leaflet.markercluster | 1.5.3 | MIT | Pin clusters |
| React Leaflet | 5.0.0 | Hippocratic-2.1 | React bindings for Leaflet |
| Lucide React | 1.58.0 | ISC | Icons |
| Motion | 14.3.0 | MIT | Navigation underline animation |
| Fraunces (@fontsource-variable/fraunces) | 5.3.0 | OFL-1.1 | Heading font |
| Inter (@fontsource-variable/inter) | 5.3.0 | OFL-1.1 | Body font |
| Vite, @vitejs/plugin-react | 6.4.4, 4.7.0 | MIT | Build (development only) |
| Tailwind CSS, @tailwindcss/vite | 4.3.3 | MIT | Styles (built into the CSS) |
| TypeScript | 5.9.3 | Apache-2.0 | Types (development only) |
| Vitest, @vitest/coverage-v8 | 3.2.7 | MIT | Tests (development only) |
| Testing Library (dom, react, jest-dom, user-event) | 10.4.2, 16.3.3, 6.9.1, 14.6.7 | MIT | Tests (development only) |
| Mock Service Worker | 2.15.0 | MIT | API stand-in in tests (development only) |
| jsdom | 26.1.0 | MIT | Browser environment in tests (development only) |
| axe-core | 4.14.0 | MPL-2.0 | Accessibility checks in tests (development only) |
| Playwright | 1.63.0 | Apache-2.0 | End-to-end tests (development only) |
| ESLint, @eslint/js, typescript-eslint, globals | 9.39.5, 9.39.5, 8.71.1, 17.13.0 | MIT | Lint (development only) |
| eslint-plugin-jsx-a11y, react-hooks, react-refresh | 6.10.2, 5.2.0, 0.5.7 | MIT | Lint rules (development only) |
| Prettier | 3.9.9 | MIT | Format (development only) |
| openapi-typescript | 7.13.0 | MIT | API types from the schema (development only) |
| @types packages (leaflet, leaflet.markercluster, node, react, react-dom) | various | MIT | Type definitions (development only) |

Packages these depend on are installed from the lock files (`frontend/package-lock.json`) and the package index, under their own licenses.

## Runtime and tools

| Software | License | Used for |
|---|---|---|
| PostgreSQL 16 | PostgreSQL License | Database |
| Python 3.13 (python:3.13-slim image) | PSF License (image: Debian packages under their licenses) | Backend runtime |
| Node.js 22 and 24 (node:22-alpine image) | MIT | Frontend build and tests |
| nginx (nginxinc/nginx-unprivileged:1.27-alpine image) | BSD-2-Clause | Serving the frontend in Docker |
| Docker and Docker Compose | Apache-2.0 | Containers |

## Services

| Service | Terms | Used for |
|---|---|---|
| OpenStreetMap map tiles | Map data © OpenStreetMap contributors, ODbL 1.0; tile usage policy | The map; the attribution is shown on the map |
| Nominatim (OpenStreetMap) | ODbL 1.0 data; Nominatim usage policy (identifying user agent, at most one request per second, results cached) | Address lookup, called from the backend |
| Wikidata | CC0 1.0 data; Wikimedia API etiquette (identifying user agent, few requests) | Names of list items in other languages |
| Render | Render terms of service (free plan) | Hosting of the backend, frontend, and database |
| GitHub and GitHub Actions | GitHub terms of service | Repository, issues, wiki, and CI/CD |
| Better Stack | Better Stack terms of service (free plan) | Log search |

## Media and data

| Content | License | Credit |
|---|---|---|
| Photos of the sample crafts, from Wikimedia Commons | CC BY 2.0, 3.0, 4.0; CC BY-SA 2.0, 3.0, 4.0; CC0; public domain (each photo's own license) | Every photo is credited with its author, license, and source in its caption and in [CREDITS.md](../backend/crafts/sample_data/CREDITS.md) |
| Texts of the sample crafts (names, places, dates, descriptions) | Written for this project; the photo pages on Wikimedia Commons are linked in CREDITS.md | No text copied |
