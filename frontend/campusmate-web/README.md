# CampusMate front end

Angular 21 app with Angular Material, laid out as described in [docs/folder-structure.md](../../docs/folder-structure.md) (ADR-031).

## First-time setup

You need Node.js 20.19+, 22.12+ or 24+ (`node --version`).

```bash
cd frontend/campusmate-web
npm install
```

## Run

The back end must be running too (see [backend/README.md](../../backend/README.md)).

```bash
npx ng serve
```

Open <http://localhost:4200> and sign in with Google. The page reloads by itself when you save a file.

## Where the API address comes from

| File | Used by | API address |
|---|---|---|
| `src/environments/environment.development.ts` | `ng serve` | `http://127.0.0.1:8001/api/v1` |
| `src/environments/environment.ts` | `ng build` (production) | `/api/v1`, set at deployment (DEP-01) |

If your back end runs on another port, change `apiBaseUrl` in `environment.development.ts`.

## Tests

```bash
npx ng test --watch=false
```

Tests use Vitest and fake the back end with `HttpTestingController`, so the back end doesn't need to be running.

## Build

```bash
npx ng build
```

The output goes to `dist/campusmate-web/`.

## Deploy (DEP-01)

Deploy the back end first (see [backend/README.md](../../backend/README.md#deploy-dep-01)).

1. In `src/environments/environment.ts`, set `apiBaseUrl` to the deployed API, for example `https://<your-service>.onrender.com/api/v1`.
2. Build and publish to Firebase Hosting; `firebase.json` holds the hosting settings:

   ```bash
   npx ng build
   npx firebase-tools login
   npx firebase-tools deploy --only hosting --project campusmate-f6440
   ```

3. In the Firebase console, check that the site's address is in Authentication → Settings → Authorized domains, and add it to `CORS_ORIGINS` on the back end.
4. Open the live site, sign in, add a subject and load the dashboard.

## Folder layout

```
src/app/
├── app.ts, app.html, app.config.ts   # root component and app-wide providers
├── routes/app.routes.ts              # top-level routes; each feature is lazy-loaded
├── core/                             # app-wide singletons, loaded once
│   ├── auth/                         # sign-in, route guards and the token on each request
│   ├── http/                         # expired sign-ins and unexpected errors
│   └── layout/shell/                 # toolbar, menu and reminder bell
├── shared/                           # reusable pieces that know nothing about any feature
└── features/<feature>/               # one folder per feature: pages, components, services, models
```

Rules (ADR-031):

1. Features don't import other features.
2. `core/` and `shared/` never import from `features/`.
3. If two features need the same thing, move it to `shared/`.

## Adding something

```bash
npx ng generate component features/subjects/pages/subjects-list
npx ng generate service features/subjects/services/subjects
```

## Troubleshooting

| Problem | Fix |
|---|---|
| **Can't reach CampusMate right now** | Start the back end, or make `apiBaseUrl` match its port. |
| `The Angular CLI requires a minimum Node.js version` | Update Node.js to a version listed above. |
| A Material component shows up unstyled | Import its module (for example `MatButtonModule`) in the component's `imports`. |
| `Port 4200 is already in use` | Stop the other `ng serve`, or run `npx ng serve --port 4300`. |
