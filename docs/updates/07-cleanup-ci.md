# Update 7: Cleanup, security upgrades, CI

## Removed
- Empty placeholder folders and `.gitkeep` files (storage ones kept).
- Unused frontend stores and types.
- Unused packages: framer-motion, lucide-react, zustand, zod, class-variance-authority, testing-library,
  jsdom, vite react plugin, eslint (and the `lint` script).
- Research records, including failed experiments, were kept.

## Fixed
- 19 tests failed on any fresh clone because they read gitignored files; they now skip there.
- npm audit: 22 known vulnerabilities (4 critical) to 0. Next.js 14 to 16, Vitest 2 to 4.

## Added
- GitHub Actions CI (backend tests; frontend type-check, tests, build).
- `docs/PROJECT_STATUS.md`.

## Verification
Local: 380 tests pass; fresh clone: 360 pass, 20 skipped. Frontend build passes; both pages checked in a
browser against the running backend.
