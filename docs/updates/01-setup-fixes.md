# Update 1: Setup fixes

## Problems
1. Backend crashed on startup with the shipped `.env.example`: `CORS_ORIGINS=http://localhost:3000` could not be
   parsed into a list (`pydantic_settings.SettingsError`). Docker Compose passes `.env` straight into the container.
2. `torch`, `einops`, `huggingface_hub` (and `safetensors`) were not in `requirements.txt`, so a fresh install
   could not import the forecaster or run its tests.
3. Dependencies used `>=`, against rule E-10 (pin all versions).

## Changes
- `app/config/settings.py`: `CORS_ORIGINS` accepts comma-separated text or a JSON list.
- `requirements.txt`: exact versions, missing packages added.
- New `tests/unit/test_settings_env.py`: `.env.example` must load.

## Verification
`python -m pytest backend/tests/unit -c backend/pytest.ini --rootdir=.` : 356 passed.
Pins match the versions tested on Python 3.14 (Windows). The Docker image (Python 3.12) was not rebuilt.
