# Changelog

## [Unreleased]

### Improvements and bug fixes

- fix: a future electricity price no longer applies before its effective date — uploads used the newest price even if it hadn't started yet, and editing a reading used any price from the same year
- backend: when a price changes between two readings, the cost is split between the prices by number of days

#### Build, Dependencies, GitHub Actions

- build(deps): bump fastapi from `0.165.0` to `0.170.4`
- build(deps): bump uvicorn from `0.55.0` to `0.58.0`
- build(deps): bump pymongo from `4.20.2` to `4.20.3`
- build(deps): bump python-multipart from `0.0.34` to `0.0.37`
- build(deps): bump pypdf from `7.2.0` to `7.4.2`
- build(deps): bump reportlab from `5.1.3` to `5.2.0`
- build(deps): bump numpy from `2.5.5` to `2.6.0`
- build(deps): bump ultralytics from `8.4.225` to `8.4.266` (model export only)
- build(deps): bump onnxslim from `0.1.99` to `0.1.101` (model export only)
- build(deps): bump onnx from `1.23.2` to `1.24.0` (model export only)
- build(deps): bump torch from `2.15.0+cpu` to `2.16.0+cpu` (model export only)
- build(deps): bump vite from `8.4.1` to `8.4.6` in `/frontend`
- build(deps): bump axios from `1.21.1` to `1.23.0` in `/frontend`
- build(deps): bump eslint from `10.16.0` to `10.17.0` in `/frontend`
- build(deps): bump typescript-eslint from `8.74.0` to `8.79.0` in `/frontend`
- build(deps): bump @vitejs/plugin-react from `6.3.0` to `6.4.0` in `/frontend`
- build(deps): bump @types/react from `19.3.3` to `19.3.4` in `/frontend`
- build(deps): bump react-easy-crop from `6.2.5` to `6.3.0` in `/frontend`
- build(deps): bump globals from `17.15.0` to `17.15.1` in `/frontend`
- build(deps): bump transitive `rolldown` from `1.3.4` to `1.6.0` in `/frontend`
- build(deps): bump transitive `semver` from `6.3.1` to `6.3.2` in `/frontend` (fixes GHSA-rfgr-cjwv-66j6)
- build(deps): bump transitive `minimatch` from `11.0.10` to `11.0.31` in `/frontend` (fixes GHSA-p9q2-3w37-w9wr)


## [1.5.1] - 02-12-2026

### Improvements and bug fixes

#### Build, Dependencies, GitHub Actions

- build: shrink the backend Docker image from 2.04 GB to 404 MB (arm64) by dropping torch, torchvision and ultralytics from the runtime. The digit model is converted to ONNX during the image build (`scripts/export_onnx.py`) and run with OpenCV DNN (`backend/services/meter_model.py`, a NumPy port of ultralytics' OBB pre/post-processing). Same readings on all 57 stored meter photos, label files within 0.004 px; inference ~3x faster on a Raspberry Pi 5 (6.6 s -> 1.9 s per photo) and startup no longer imports torch
- build: the runtime image no longer needs apt packages (`libgl1`, `libxcb1`, `libglib2.0-0`), installs into a pip-less venv without `.pyc` files and strips bundled `tests/`
- build(deps): split requirements — `requirements.txt` (runtime), `requirements-dev.txt` (+ test tools; CI uses it), `requirements-model.txt` (training, augmentation and ONNX export: torch, ultralytics, onnx, albumentations; Python 3.14)
- ci: give the backend and frontend Docker builds separate GitHub Actions cache scopes, so a release no longer overwrites one image's build cache with the other's


## [1.5.0] - 02-12-2026

### Features

- feat: flag suspicious readings right after upload — low-confidence digits, a reading lower than the previous one, a changed digit count, or usage far above the recent average — and open a review dialog showing the detected digits so the user can keep, correct, or delete & retake the reading
- feat: "Help improve WattBot" (History → Export): a guided two-step dialog to download corrected readings as a ready-to-train YOLO OBB dataset and share it through a new GitHub issue form (`.github/ISSUE_TEMPLATE/training-data.yml`); readings where the model found the wrong number of digits go to `needs_annotation/`. API: `GET /monthly-consumptions/training-data` and `GET /monthly-consumptions/training-data/summary`
- docs: README sections on checking/correcting readings and sharing training data; maintainer guide `docs/retraining.md`

### Improvements and bug fixes

- backend: a reading lower than the previous one is now saved (price `0`, flagged for review) instead of being rejected with a misleading "reading for this month already exists" 409; only an identical reading is treated as a duplicate
- backend: duplicate uploads are rejected before the images are stored in GridFS, so they no longer leave orphaned files
- backend: remove stray `from torch.fft import ifft` import from `crud_monthly_consumption.py`
- fix: Settings showed "Update available" for any version different from the latest release, so dev and `:edge` builds (e.g. `1.4.1-dev`) were told to "update" to the older `1.4.0`; versions are now compared properly (`1.4.1-dev` > `1.4.0`, < `1.4.1`), the notice links to the release page, and the debug `console.log`s are removed
- fix: prices showed the raw code "usd" instead of "$" on fresh installs — the default currency is now `USD`, and the frontend's three duplicated currency-symbol helpers are replaced by one case-insensitive `currency.ts`

#### Build, Dependencies, GitHub Actions

- build(docker): add BuildKit pip cache mount (`--mount=type=cache,target=/root/.cache/pip`) to speed up layer rebuilds
- build(ci): add `cache: pip` to `setup-python` in `build-backend.yml` for faster dependency installs
- build(ci): add `cache: npm` to `setup-node` in `build-frontend.yml` for faster dependency installs
- build(ci): add `cache-from/cache-to: type=gha,mode=max` to Docker build steps in `build-backend.yml`, `build-frontend.yml` and `build-release.yml` — reduced backend CI from ~22 min to ~3.5 min
- build(docker): bump python from `3.13-slim` to `3.15-slim`
- build(ci): bump python-version from `3.13` to `3.15` in `build-backend.yml` and `test-coverage.yml`
- build(deps): bump torch from `2.12.1+cpu` to `2.15.0+cpu`
- build(deps): bump torchvision from `0.27.1+cpu` to `0.29.2+cpu`
- build(deps): bump fastapi from `0.138.0` to `0.165.0`
- build(deps): bump uvicorn from `0.49.0` to `0.55.0`
- build(deps): bump ultralytics from `8.4.75` to `8.4.225`
- build(deps): bump pydantic from `2.13.4` to `2.14.4`
- build(deps): bump pymongo from `4.17.0` to `4.20.2`
- build(deps): bump opencv-python-headless from `4.13.0.92` to `5.1.0.95`
- build(deps): bump numpy from `2.5.0` to `2.5.5`
- build(deps): bump pandas from `3.0.3` to `3.1.2`
- build(deps): bump reportlab from `5.0.0` to `5.1.3`
- build(deps): bump pypdf from `6.14.2` to `7.2.0`
- build(deps): bump python-multipart from `0.0.32` to `0.0.34`
- build(deps): bump httpx from `0.28.1` to `0.29.0`
- build(deps): bump pytest from `9.1.1` to `9.2.0`
- build(deps): bump pytest-asyncio from `1.4.0` to `1.5.0`
- build(deps): bump @mui/material from `9.1.2` to `9.6.0` in `/frontend`
- build(deps): bump @mui/icons-material from `9.1.1` to `9.6.0` in `/frontend`
- build(deps): bump @types/react from `19.2.16` to `19.3.3` in `/frontend`
- build(deps): bump @types/react-dom from `19.2.3` to `19.3.0` in `/frontend`
- build(deps): bump @vitejs/plugin-react from `6.0.3` to `6.3.0` in `/frontend`
- build(deps): bump react from `19.2.7` to `19.3.1` in `/frontend`
- build(deps): bump react-dom from `19.2.7` to `19.3.1` in `/frontend`
- build(deps): bump react-easy-crop from `6.0.2` to `6.2.5` in `/frontend`
- build(deps): bump axios from `1.18.1` to `1.21.1` in `/frontend`
- build(deps): bump vite from `8.1.0` to `8.4.1` in `/frontend`
- build(deps): bump eslint from `10.4.1` to `10.16.0` in `/frontend`
- build(deps): bump globals from `17.7.0` to `17.15.0` in `/frontend`
- build(deps): bump typescript-eslint from `8.62.0` to `8.74.0` in `/frontend`
- build(deps): bump eslint-plugin-react-refresh from `0.5.3` to `0.5.8` in `/frontend`
- build(deps): bump transitive `minimatch` from `10.2.5` to `11.0.10` in `/frontend` (fixes GHSA-cf2h-pxjq-68xw, GHSA-c859-jr93-m5j4, GHSA-hqmv-qgp3-jx75)
- build(deps): bump transitive `cross-spawn` from `7.0.6` to `7.1.2` in `/frontend` (fixes GHSA-ghv9-86vm-4v8m)
- build(deps): bump transitive `browserslist` from `4.28.4` to `4.28.9` in `/frontend`
- build(deps): bump transitive `brace-expansion` from `5.0.6` to `5.0.12` in `/frontend`
- build(deps): bump transitive `follow-redirects` from `1.16.0` to `1.16.2` in `/frontend`
- build(deps): bump docker/build-push-action from `7.2.0` to `7.4.0`
- build(deps): bump actions/checkout from `6` to `7`
- build(deps): bump actions/setup-python from `6` to `7`
- build(deps): bump actions/setup-node from `6` to `7`

## [1.4.0] - 25-06-2026

### Improvements and bug fixes

- frontend: add mobile bottom navigation bar (Upload / History / Prices / Settings) replacing the desktop tab strip on small screens
- frontend: make AppBar sticky with frosted-glass backdrop-blur effect
- frontend: make desktop tab bar sticky below the AppBar
- frontend: replace plain "Loading…" Suspense fallback with a centered `CircularProgress` spinner
- frontend: add colored left-border accents and hover shadow to all stat cards in Consumption Stats (primary / info / success / warning)
- frontend: apply semantic MUI colors to stat card icons (info, success, warning) instead of uniform primary
- frontend: fix text overflow in spending and average stats (changed `wordBreak: break-all` → `whiteSpace: nowrap`)
- frontend: add `usageTrendPct` field to `ConsumptionStats` type for % change vs. 3-month average
- frontend: switch `API_URL` fallback from `||` to `??` (nullish coalescing) in `config.ts`
- build(vite): add dev-server proxy in `vite.config.ts` for API routes (`/monthly-consumption`, `/settings`, `/electricity-prices`, `/electricity-price`) so local dev works without CORS issues
- docs: update remote-deployment note and add dev-server proxy documentation to `README.md`
- chore: add `.env.local` and `.env.*.local` to `.gitignore`

#### Build, Dependencies, GitHub Actions

- build(docker): switch to CPU-only PyTorch (`torch==2.12.1+cpu`, `torchvision==0.27.1+cpu`) to reduce Docker image size (~3GB → ~1.7GB)
- build(docker): replace `opencv-python` with `opencv-python-headless` to drop GUI dependencies
- build(deps): add PyTorch CPU wheel index URL to `requirements.txt` for CI compatibility
- build(deps): bump @types/react from `19.2.14` to `19.2.16` in `/frontend`
- build(deps): bump @mui/material from `7.3.8` to `9.1.2` in `/frontend`
- build(deps): bump @mui/icons-material from `7.3.8` to `9.1.1` in `/frontend`
- build(deps): bump vite from `7.3.1` to `8.1.0` in `/frontend`
- build(deps): bump typescript from `~5.9.3` to `~6.0.3` in `/frontend`
- build(deps): bump eslint from `9.39.2` to `10.4.1` in `/frontend`
- build(deps): bump @eslint/js from `9.39.2` to `10.0.1` in `/frontend`
- build(deps): bump @vitejs/plugin-react from `5.2.0` to `6.0.3` in `/frontend`
- build(deps): bump eslint-plugin-react-hooks from `7.0.1` to `7.1.1` in `/frontend`
- build(deps): bump globals from `17.4.0` to `17.7.0` in `/frontend`
- build(deps): bump react and react-dom from `19.2.4` to `19.2.7` in `/frontend`
- build(deps): bump typescript-eslint from `8.57.2` to `8.62.0` in `/frontend`
- build(vite): switch manualChunks from static object to function-based approach for reliable chunk splitting
- build(deps): bump nginx from `1.29` to `1.31` in `/frontend`
- build(deps): bump node from `25` to `26` in `/frontend`
- build(deps): bump docker/build-push-action from `6.19.2` to `7.2.0`
- build(deps): build(deps): bump docker/setup-buildx-action from `3` to `4`
- build(deps): bump docker/login-action from `3` to `4`
- build(deps): bump the torch-stack group with 3 updates from `2.9.1` to `2.12.1` and torchvision to `0.27.1`;
- build(docker): upgrade Python `3.11` → `3.13`
- build(deps): bump fastapi from `0.135.2` to `0.138.0`
- build(deps): bump ultralytics from `8.4.30` to `8.4.75`
- build(deps): bump pandas from `3.0.1` to `3.0.3`
- build(deps): bump numpy from `2.4.3` to `2.5.0`
- build(deps): bump axios from `1.13.6` to `1.18.0` in `/frontend`
- build(deps): bump eslint-plugin-react-refresh from `0.5.2` to `0.5.3` in `/frontend`
- build(deps): bump @vitejs/plugin-react from `5.1.4` to `5.2.0` in `/frontend`
- build(deps): fix security vulnerabilities via `npm audit fix`
- build(deps): bump pypdf from `6.9.2` to `6.14.2`
- build(deps): bump pymongo from `4.16.0` to` 4.17.0`
- build(deps): bump reportlab from `4.4.10` to `5.0.0`
- build(deps): bump python-multipart from `0.0.22` to `0.0.32`
- build(deps): bump pytest from `9.0.2` to `9.1.1`
- build(deps): bump pytest-asyncio from `1.3.0` to `1.4.0`
- build(deps): bump uvicorn from `0.42.0` to `0.49.0`
- build(deps): bump pydantic from `2.12.5` to `2.13.4`
- build(deps): bump axios from `1.14.0` to `1.18.1`
- build(deps): bump react-easy-crop from `5.5.7` to `6.0.2` in `/frontend`

## [1.3.0] - 27-03-2026

### Improvements and bug fixes

- feat(model): upgrade YOLO11s-obb → YOLO26s-obb (+5.4 mAP50-95, ~7.9% improvement)
- perf(backend): reduce Docker image size (~2.8GB → ~1.2GB) via multi-stage build
- frontend: display “Last Update” as client upload time (`YYYY-MM-DD HH:mm:ss`, 24-hour)
- frontend: add `Monthly Usage` in consumption history (desktop + mobile), calculated chronologically between readings

#### Build, Dependencies, GitHub Actions

- build(deps): Bump pypdf from `6.5.0` to `6.9.2`
- build(deps): Bump pymongo from `4.15.5` to `4.16.0`
- build(deps): Bump ultralytics from `8.3.250` to `8.4.30`
- build(deps): Bump python-multipart from `0.0.21` to `0.0.22`
- build(deps): Bump opencv-python from `4.12.0.88` to `4.13.0.92`
- build(deps): Bump pandas from `2.3.3` to `3.0.0`
- build(deps): Bump reportlab from `4.4.7` to `4.4.10`
- build(deps): Bump fastapi from `0.128.0` to `0.135.2`
- build(deps): Bump starlette from `0.50.0` to `1.0.0`
- build(deps): Bump uvicorn from `0.40.0` to `0.42.0`
- build(deps): Bump pandas from `3.0.0` to `3.0.1`
- build(deps): Bump @mui/icons-material from `7.3.6` to `7.3.8` in `/frontend`
- build(deps): Bump @mui/material from `7.3.6` to `7.3.8` in `/frontend`
- build(deps): Bump @types/react from `19.2.7` to `19.2.14` in `/frontend`
- build(deps): Bump axios from `1.13.2` to `1.13.4` in `/frontend`
- build(deps): Bump globals from `17.0.0` to `17.4.0` in `/frontend`
- build(deps): Bump react from `19.2.3` to `19.2.4` in `/frontend`
- build(deps): Bump react-dom from `19.2.3` to `19.2.4` in `/frontend`
- build(deps): Bump typescript-eslint from `8.51.0` to `8.57.2` in `/frontend`
- build(deps): Bump vite from `7.3.0` to `7.3.1` in `/frontend` 
- build(deps): Bump @vitejs/plugin-react from `5.1.2` to `5.1.4` in `/frontend`
- build(deps): Bump eslint-plugin-react-refresh from `0.4.26` to `0.5.2` in `/frontend`
- build(deps): bump docker/build-push-action from `6.18.0` to `6.19.2`
- build(deps): Bump numpy from `2.4.2` to `2.4.3`
- build(deps): Bump pytest-cov from `7.0.0` to `7.1.0`
- build(deps): Bump react-easy-crop from `5.5.6` to `5.5.7` in `/frontend`


## [1.2.3] - 05-01-2026

### Improvements and bug fixes

- Add export functionality for monthly consumption data in CSV, XLSX, and PDF formats.
- Fix correct endpoint route for creating electricity price.

#### Build, Dependencies, GitHub Actions

- build(deps): bump actions/checkout from 5 to 6
- build(deps): Bump @mui/icons-material from 7.3.4 to 7.3.6 in /frontend
- build(deps): Bump @mui/material from 7.3.4 to 7.3.6 in /frontend
- build(deps): Bump react from 19.2.0 to 19.2.3 in /frontend
- build(deps): Bump react-dom from 19.2.0 to 19.2.3 in /frontend
- build(deps): Bump react-easy-crop from 5.5.3 to 5.5.6 in /frontend
- build(deps): Bump @types/react from 19.2.2 to 19.2.7 in /frontend
- build(deps): Bump @types/react-dom from 19.2.2 to 19.2.3 in /frontend
- build(deps): Bump @vitejs/plugin-react from 5.1.0 to 5.1.2 in /frontend
- build(deps): Bump axios from 1.13.1 to 1.13.2 in /frontend
- build(deps): Bump eslint from 9.39.0 to 9.39.2 in /frontend
- build(deps): Bump typescript-eslint from 8.46.2 to 8.51.0 in /frontend
- build(deps): Bump vite from 7.1.12 to 7.3.0 in /frontend
- build(deps): Bump @eslint/js from 9.37.0 to 9.39.2 in /frontend
- build(deps): Bump eslint-plugin-react-refresh from 0.4.23 to 0.4.26 in /frontend
- build(deps): Bump eslint-plugin-react-hooks from 6.1.1 to 7.0.1 in /frontend
- build(deps): Bump globals from 16.4.0 to 17.0.0 in /frontend
- build(deps): Bump torch from 2.9.0+cpu to 2.9.1+cpu
- build(deps): Bump torchvision from 0.24.0 to 0.24.1
- build(deps): Bump torchaudio from 2.9.0 to 2.9.1
- build(deps): Bump albumentations from 2.0.7 to 2.0.8
- build(deps): Bump fastapi from 0.120.4 to 0.128.0
- build(deps): Bump pydantic from 2.12.3 to 2.12.5
- build(deps): Bump pydantic_core from 2.41.4 to 2.41.5
- build(deps): Bump pymongo from 4.15.3 to 4.15.5
- build(deps): Bump starlette from 0.49.1 to 0.50.0
- build(deps): Bump ultralytics from 8.3.223 to 8.3.248
- build(deps): Bump uvicorn from 0.37.0 to 0.40.0
- build(deps): Bump python-multipart from 0.0.19 to 0.0.21
- build(deps): Bump opencv-python from 4.12.0.88 to 4.12.0.88
- build(deps): Bump pytest from 8.4.2 to 9.0.2
- build(deps): Bump pytest-asyncio from 1.2.0 to 1.3.0
- build(deps): Bump httpx from 0.28.0 to 0.28.1
- build(deps): Bump pytest-cov from 7.0.0 to 7.0.0

## [1.2.2] - 01-11-2025

### Improvements and bug fixes

 - frontend: Add yearly totals view to consumption history with toggle between monthly and yearly views
 - frontend: Update favicon to new wattbot icon
 - frontend: Add route-level lazy-loading with Suspense for heavy pages to reduce initial bundle size
 - frontend: Split vendor chunks (react/react-dom, MUI) via Vite manualChunks for better caching
 - frontend: Fix React list key warning in `ConsumptionHistory`
 - frontend: Replace `any` types and remove unused vars to satisfy ESLint rules

#### Build, Dependencies, GitHub Actions

- build(deps): Bump torch-stack group from 2.8.0+cpu to 2.9.0+cpu
- build(deps): Bump pydantic from 2.11.10 to 2.12.3
- build(deps): Bump pydantic_core from 2.33.2 to 2.41.4
- build(deps): Bump pytest-asyncio from 1.1.0 to 1.2.0
- build(deps): Bump pytest-cov from 6.2.1 to 7.0.0
- build(deps): Bump uvicorn from 0.35.0 to 0.38.0
- build(deps): Bump starlette from 0.47.3 to 0.49.1
- build(deps): Bump fastapi from 0.116.1 to 0.120.4
- build(deps): Bump pymongo from 4.14.1 to 4.15.3
- build(deps): Bump ultralytics from 8.3.194 to 8.3.223
- build(deps): Bump @mui/material from 7.3.1 to 7.3.3 in /frontend
- build(deps): Bump @mui/icons-material from 7.3.2 to 7.3.4 in /frontend
- build(deps): Bump typescript-eslint from 8.42.0 to 8.45.0 in /frontend
- build(deps): Bump @vitejs/plugin-react from 4.7.0 to 5.0.4 in /frontend
- build(deps): Bump @types/react from 19.1.6 to 19.2.0 in /frontend
- build(deps): Bump @types/react-dom from 19.1.7 to 19.2.0 in /frontend
- build(deps): Bump react from 19.1.0 to 19.2.0 in /frontend
- build(deps): Bump react-dom from 19.1.0 to 19.2.0 in /frontend
- build(deps): Bump react-easy-crop from 5.5.0 to 5.5.3 in /frontend
- build(deps): Bump eslint from 9.32.0 to 9.37.0 in /frontend
- build(deps): Bump @eslint/js from 9.32.0 to 9.37.0 in /frontend
- build(deps): Bump axios from 1.9.0 to 1.12.2 in /frontend
- build(deps): Bump globals from 16.3.0 to 16.4.0 in /frontend
- build(deps): Bump typescript from 5.8.3 to 5.9.3 in /frontend
- build(deps): Bump eslint-plugin-react-refresh from 0.4.20 to 0.4.23 in /frontend
- build(deps): Bump eslint-plugin-react-hooks from 5.2.0 to 6.1.1 in /frontend
- build(deps): Bump actions/setup-node from 4 to 5
- build(deps): Bump actions/setup-python from 5 to 6
- build(deps): Bump vite from 7.1.4 to 7.1.12 in /frontend

## [1.2.1] - 06-09-2025

### Improvements and bug fixes

- Implemented 409 conflict error handling for duplicate meter readings with user-friendly alerts.
- Enhanced Reading Details UI with larger photos (500px on desktop) and improved side-by-side layout
- Added Usage Trend metric to consumption dashboard with tooltip explanation
- Improved dashboard layout with all stats cards
- Enhanced mobile responsiveness and visual spacing throughout the interface 
- Fix average calculation in history consumption 

#### Build, Dependencies, GitHub Actions

- Update Nginx base image to version 1.29 in Dockerfile
- Removed unused deps in `package.json`
- build(deps): Bump pytest-asyncio from 1.0.0 to 1.1.0
- build(deps): Bump pymongo from 4.13.0 to 4.14.1
- build(deps): Bump uvicorn from 0.34.3 to 0.35.0
- build(deps): Bump ultralytics from 8.3.146 to 8.3.194
- build(deps): Bump fastapi from 0.115.12 to 0.116.1
- build(deps): Bump starlette from 0.46.2 to 0.47.3
- build(deps): Bump opencv-python from 4.11.0.86 to 4.12.0.88
- build(deps): Bump torch-stack group from 2.7.0+cpu to 2.8.0+cpu
- build(deps): Bump @eslint/js from 9.28.0 to 9.32.0 in /frontend
- build(deps): Bump @vitejs/plugin-react from 4.5.2 to 4.7.0 in /frontend
- build(deps): Bump @mui/icons-material from 7.1.1 to 7.3.2 in /frontend
- build(deps): Bump @mui/material from 7.2.0 to 7.3.1 in /frontend
- build(deps): Bump @emotion/styled from 11.14.0 to 11.14.1 in /frontend
- build(deps): Bump vite from 6.3.5 to 7.1.4 in /frontend
- build(deps): Bump globals from 16.2.0 to 16.3.0 in /frontend
- build(deps): Bump react-dom and @types/react-dom in /frontend
- build(deps): Bump form-data from 4.0.2 to 4.0.4 in /frontend
- build(deps): Bump react-easy-crop from 5.4.2 to 5.5.0 in /frontend
- build(deps): Bump typescript-eslint from 8.33.0 to 8.42.0 in /frontend
- build(deps): Bump pytest from 8.4.1 to 8.4.2


## [1.2.0] - 07-07-2025

### Improvements
- Added a new cropper component to allow users to crop images, improving the accuracy of meter reading detection.
- Added a popup when the retry has failed, asking the user to open an issue on GitHub for assistance.
- Added file removal functionality to image upload component
- Refactor ConsumptionHistory component to improve readability and functionality, update imports, enhance mobile view.
- Added ability to recalculate price when changing the date of the consumption

#### Build, Dependencies, GitHub Actions
- Added code coverage reporting to the project with coveralls for better code quality tracking.
- Added tests for the backend `api` and `crud` code
- Added badges in `README.md`

## [1.1.1] - 16-06-2025

### Improvements
- Split components into separate files for better organization and maintainability.

## [1.1.0] - 11-06-2025

### Improvements

- Dark mode support for automatic OS theme detection, the `darkMode` option can now be set to `auto`.
- Refactor the entire frontend codebase to use `MUI` components, enhancing the UI readability and maintainability.

#### Build, Dependencies, GitHub Actions

- Bump `uvicorn` to version `0.34.3`

## [1.0.0] - 02-06-2025

[1.5.1]: https://github.com/NirKli/WattBot/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/NirKli/WattBot/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/NirKli/WattBot/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/NirKli/WattBot/compare/v1.2.3...v1.3.0
[1.2.3]: https://github.com/NirKli/WattBot/compare/v1.2.2...v1.2.3
[1.2.2]: https://github.com/NirKli/WattBot/compare/v1.2.1...v1.2.2
[1.2.1]: https://github.com/NirKli/WattBot/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/NirKli/WattBot/compare/v1.1.1...v1.2.0
[1.1.1]: https://github.com/NirKli/WattBot/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/NirKli/WattBot/compare/v1.0.0...v1.1.0