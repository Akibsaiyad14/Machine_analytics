# Analytics_of_test

Lightweight analytics pipeline for factory machine data. Reads device logs from source databases, stores incremental copies locally, runs per-machine analytics, and emits results via socket/API.

## Overview
- Reads data from configured factories and stores local SQLite copies (Database/).
- Runs analytics per-machine (parallel where possible) and writes aggregated results to load DBs and API tables.
- Listens for socket events to trigger on-demand analytics for single machines.

## Quick start

Prerequisites:
- Python 3.8+ and a working Python environment.
- Install Python dependencies (see `req.txt`):

```bash
python -m pip install -r req.txt
```

Common commands:

- Run cron-style orchestration that spawns analytics for configured factories:

```bash
python runCron.py
```

- Run analytics for a specific factory (required `-f` factory name):

```bash
python runAnalytics.py -f "Factory Name"
```

- Read and cache data from a factory into the local `Database/` sqlite files:

```bash
python readData.py -f "Factory Name"
```

- Start the socket listener that triggers analytics on real-time events:

```bash
python pySoketClient.py
```

## Important files and folders
- `runCron.py` — top-level entry that starts analytics for configured factories.
- `runAnalytics.py` — core per-factory orchestration; spawns per-machine workers.
- `readData.py` — pulls incremental tables from source DBs and writes local sqlite copies under `Database/`.
- `pySoketClient.py` — socket client which listens for events and triggers per-machine analytics.
- `storeFact.py` — helpers to transform and store final aggregated data.
- `createStateTables.py` — utility to (re)create state tables used by analytics.
- `partAnalyitcs_test/` — older/part analytics tooling invoked for some factories.
- `v3code/` — core library code (DB helpers, machine-type processors, config loaders, transformers).
- `Database/` — local SQLite files created by `readData.py` (do not commit real DB files to git).
- `req.txt` — Python dependencies used by the project.

## Configuration and secrets
- Main runtime configuration and API/source metadata live in `v3code/confige/main.py` and are populated from API endpoints.
- Secrets and environment-specific values (database credentials, socket credentials, `PYTHON_ENV`, email API keys) are stored in `v3code/private_data.py`. Do NOT commit that file or any secret values to version control. Keep private values out of the README — this repository intentionally omits any credentials.

## Runtime notes
- The system uses local sqlite copies per factory to avoid long-running DB reads from production servers.
- Processes create marker folders under `runningFactory/` to prevent overlapping runs for the same machine.
- `CONCURRENTPROCESS` and related concurrency controls are defined in `runAnalytics.py`.

## Logs
- Scripts write simple console logs and append to small log files in the repo. Review `log/` and `lsocket_log.txt/` if present.

## Development
- To inspect or change machine-type behavior, look into `v3code/ioTypeMachine/`, `v3code/mtConnectTypeMachine/`, and `v3code/setAppTypeMachine/`.
- DB helpers are in `v3code/DBhelper/`.

## Safety and cleanup
- Do not check in `Database/` sqlite files or `v3code/private_data.py`.
- Use `.gitignore` to exclude runtime DBs and logs.

## If something fails
- Check the local sqlite files in `Database/` for expected tables.
- Increase logging by toggling `DEBUG`/`SHALLOWDEBUG` in `v3code/confige/main.py` (do not expose secrets when sharing logs).

## TODO / Next steps
- Add a small `docker-compose` or virtualenv setup to reproduce environment easily.
- Add example `config.json` (sanitized) and a CONTRIBUTING guide for new developers.

# Analytics 

Python script for Nytt Analytics





## Run Locally

Clone the project


create private_data.py file with below data

```bash

THISSCRIPTFORIP = 'localhost'
EMAILAPIKEY  = 'API_KEY_FOR_SENDGRID'
EMAILRECIVER  = 'EMAILRECIVER'
CCEMAILS  = ['CCEMAIL1', 'CCEMAIL2']


# connection creadentials
USERNAME = 'DB_USERNAME'
PASSWORD = 'DB_PASSWORD'
HOST = 'DB_HOST'

```

