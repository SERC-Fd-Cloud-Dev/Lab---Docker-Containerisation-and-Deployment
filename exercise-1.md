# Exercise 1 — Containerise and configure the Equipment Status API

The equipment facility needs a reproducible way to run its API on a developer machine and in the cloud. Start with an existing FastAPI application, move it from SQLite to PostgreSQL, then run the same application image against either database by changing runtime configuration.

**Estimated time:** 120 minutes including demonstrations, checks and reflection  
**Work:** Individual  
**Prerequisites:** Basic Git, Python, SQLAlchemy/Alembic and HTTP requests  
**Starting point:** Your student repository’s starter on main, with app/, migrations/, tests/ and scripts/  
**What you will produce:** A Dockerfile, .dockerignore, two working database configurations and a diagnosis backed by observations

[Back to the lab overview](README.md)

## Learning outcomes

1. Explain how a Docker image becomes a container and how host ports reach it.
2. Apply one migration history to SQLite and PostgreSQL and verify the requested runtime database.
3. Diagnose an application container’s failed database connection using configuration, network and log evidence.

## Before you start

### Key idea

An **image** is a packaged filesystem and settings, built from a Dockerfile and its build context. A **container** is a running instance with a writable layer. A VM includes a guest OS. Containers share the host kernel while isolating processes and their filesystem views. Removing a container discards its writable layer. A mounted volume or an external database can keep data beyond that lifecycle.

~~~mermaid
flowchart TD
    C["Client in the Codespace"] -->|"host port 8000"| A["API process or container"]
    A -->|"DATABASE_URL chooses one"| Q{"Database target"}
    Q --> S["SQLite file"]
    Q -->|"TCP 5432 on Docker bridge"| P["Existing PostgreSQL service"]
~~~

For a native Python process, verify the published PostgreSQL host port. A container has its own loopback address. In the Docker run, the app uses a hostname on a network shared with PostgreSQL.

### Check your starting environment

1. Open your own Codespace from the lab overview. In a local clone use Python 3.14 and activate a virtual environment, for example **python3.14 -m venv .venv** then **. .venv/bin/activate** in Bash. Use the supplied environment directly in Codespaces.
2. From the repository root, check **python --version**, **docker version** (both Client and Server), and **git status --short**. Create a working branch, for example **git switch -c week12/containerise**. Resume an existing working branch if you already made one.
3. Use a terminal at the repository root for the following commands. The example contains a disposable dummy key. Use a private local value in your own .env.

~~~bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
cp -n .env.example .env
set -a
. ./.env
set +a
python -m alembic upgrade head
sh scripts/start.sh
~~~

**Initial checkpoint**

- **Run or inspect:** In a second terminal, run **curl -fsS http://127.0.0.1:8000/health** and **curl -fsS http://127.0.0.1:8000/equipment**.
- **Expected result:** Readiness JSON reports the database up. A fresh migrated database returns an empty equipment list.
- **Why this matters:** The starter, dependency set and SQLite schema work before Docker enters the exercise.
- **If it differs:** Check the startup terminal and that you sourced .env from this repo. Retry after fixing the indicated failure. Stop the app with Ctrl+C before changing engine or reusing port 8000.

> **Environment help:** See [Using your Cloud Development Codespace](README-codespace.md). In a local clone, use an existing disposable PostgreSQL service or a tutor-provided local instance.

## Part 1 — Guided walkthrough

**Goal:** Observe one build and run cycle, then switch a native API process to PostgreSQL.

1. **Understand** The example prints one text file over HTTP. Its Dockerfile selects a Python base image, sets a working directory, copies the file and uses **CMD** to start the server. **EXPOSE** documents port 8080. **-p** actually publishes it.
2. **Predict** Identify which commands need the image tag and which need the container name. Predict the result of calling port 8080 on the Codespace itself when the published host port is 8081.
3. **Do** Use this complete, smaller example before working on the API image.

~~~bash
docker build -t week12-message:1 examples/http-message
docker run -d --name week12-message -p 127.0.0.1:8081:8080 week12-message:1
curl -fsS http://127.0.0.1:8081/message.txt
docker ps --filter name=week12-message
docker inspect --format '{{.Config.Image}}' week12-message
docker logs week12-message
docker stop week12-message
docker rm week12-message
docker image ls week12-message
~~~

   The build’s final argument selects the only files available to **COPY**. The tag is a human label. The stopped/removed instance disappears while the image stays available. Remove only your own example container.

4. **Do** In Codespaces, open the preinstalled **Services Manager**, find **PostgreSQL** and start it. Wait for it to be running. Inspect the configured SQLTools host and port; the template uses localhost and 5432. Retrieve the disposable local password through its existing settings. Prompt for it without displaying it and encode just the password component. The example assumes port 5432 was confirmed.

~~~bash
export PG_ENCODED_PASSWORD="$(python -c 'from getpass import getpass; from urllib.parse import quote; print(quote(getpass("Local PostgreSQL password: "), safe=""))')"
export DATABASE_URL="postgresql+psycopg://postgres:$PG_ENCODED_PASSWORD@127.0.0.1:5432/postgres"
python -m scripts.check_db
python -m alembic upgrade head
sh scripts/start.sh
~~~

   The scheme selects the SQLAlchemy dialect and driver. The host and port identify where the current process can connect. The final path identifies the database. Alembic creates tables and records a schema revision in that database. Rows from SQLite stay in the SQLite file.

### Checkpoint 1

- **Check:** Look for **postgresql: SELECT 1 succeeded** and use the second terminal to call /health and /equipment again.
- **Expected:** Both HTTP checks work against PostgreSQL. Existing rows, if any, depend on this database’s state.
- **Explain:** Why can the same Alembic revision be present in both databases while their rows differ?
- **If stuck:** Confirm Services Manager started the service. Use the supplied probe rather than displaying your URL. An **@** inside the password must become **%40** inside the password component. For another local topology use the reachable host, port and database your tutor confirms.

## Part 2 — Guided application

**Goal:** Build a reusable Equipment API image and verify SQLite in a container.

1. At the repository root, create **Dockerfile** using the same **FROM**, **WORKDIR**, **COPY**, **EXPOSE** and **CMD** pattern. Use Python 3.14 slim and a predictable work directory. Take **requirements.txt** first, then add an image-build **RUN** instruction to install it with **python -m pip install --no-cache-dir -r requirements.txt**. Dependency pins and copying requirements first make builds consistent and allow the dependency layer to be cached.
2. Copy **app/**, **migrations/**, **alembic.ini** and **scripts/start.sh** to corresponding locations. Decide whether to copy the full **scripts/** directory so the optional diagnostic module is available. Use an exec-form **CMD** to run the supplied start script through **sh**. The script runs Alembic at **container start**, then replaces the shell with Uvicorn listening on 0.0.0.0 and **PORT** (8000 by default). Building the image needs zero database credentials.
3. Write **.dockerignore** in the same directory. Keep .git, virtual environments, caches, local DB files and all .env variants (including the examples if unused) out of the build context. For a focused comparison, inspect **examples/http-message/Dockerfile**. Check that your CI/dev-only dependencies are absent from the runtime requirements.
4. Stop the native API if it is still running. Ensure that the saved **.env** file specifies SQLite and PORT=8000. Build and run:

~~~bash
docker build -t equipment-api:week12 .
docker run -d --name equipment-sqlite --env-file .env -p 127.0.0.1:8000:8000 equipment-api:week12
docker logs equipment-sqlite
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/equipment
docker stop equipment-sqlite
docker rm equipment-sqlite
~~~

### Checkpoint 2

- **Check:** See whether the Docker build succeeds, the startup probe responds and the list can be read.
- **Expected:** The container creates its own disposable SQLite database. The build does not depend on a running database.
- **Explain:** What changes require a rebuild? What changes require a new container with the same image?
- **If stuck:** Look for a missing copied filename, shell path or module; check host versus container port and **docker logs** before rebuilding repeatedly.

## Part 3 — Supported practice

**Goal:** Run the same image on a network with the existing PostgreSQL service.

**Requirements**

- Reuse the service started in Services Manager. Identify it with **docker ps --filter publish=5432 --format '{{.ID}}\t{{.Names}}\t{{.Ports}}'** and confirm the container owner, desktop label and port from the service panel. If the list is empty or ambiguous, use the troubleshooting checks before connecting a container.
- For a PostgreSQL container visible to the same Docker daemon, use a user-defined bridge and attach the existing container with a DNS alias. For example, create **week12-lab** with **docker network create week12-lab**. Set **PG_CONTAINER** to the confirmed name. Use **docker network connect --alias equipment-db week12-lab "$PG_CONTAINER"** once and verify the membership with **docker network inspect week12-lab --format '{{range .Containers}}{{println .Name}}{{end}}'**. If the network already exists, inspect it before changing anything.
- In the same terminal that has **PG_ENCODED_PASSWORD** and **API_KEY**, create an untracked environment file. The following uses a host reachable **from the API container**, distinct from the native loopback route. Use the observed port if your local setup differs. Confirm git ignores this file.

~~~bash
umask 077
printf 'DATABASE_URL=postgresql+psycopg://postgres:%s@equipment-db:5432/postgres\nAPI_KEY=%s\nAPP_ENV=development\nPORT=8000\n' \
  "$PG_ENCODED_PASSWORD" "$API_KEY" > .env.pg-docker
git check-ignore .env.pg-docker
docker run -d --name equipment-pg --network week12-lab --env-file .env.pg-docker \
  -p 127.0.0.1:8000:8000 equipment-api:week12
~~~

**Suggested milestones:** Confirm the network member, confirm container startup in its logs, then read equipment and compare /health with /status. Use **python scripts/request.py GET /status --expect 200** from the host. The optional Open-Meteo reading can be degraded even with a usable database. Open-Meteo current readings are normalised by this teaching API. [Open-Meteo](https://open-meteo.com/en/docs) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### Checkpoint 3

- **Check:** Verify /health, /status and a read after creating a local dummy record. Use your saved **API_KEY** from .env and the supplied HTTP helper. A valid body looks like **{"name":"Local check","location":"Training yard","status":"operational"}**.

~~~bash
python scripts/request.py POST /equipment --auth --expect 201 \
  --json '{"name":"Local check","location":"Training yard","status":"operational"}'
python scripts/request.py GET /equipment --expect 200
~~~

- **Expected:** The public list includes the dummy record, and the JSON status marks **database** up.
- **Explain:** Which component resolves **equipment-db**, and why did the native process use a different address?
- **If stuck:** Inspect startup and both containers’ network memberships. A Docker network alias works only on that network.

## Part 4 — Partially independent task (required)

**Challenge:** Diagnose a nearby configuration fault. Stop/remove your API instance, then create an ignored copy of the PostgreSQL environment file and give the copy a deliberately mistaken database host. Keep the database itself running. Capture the first failed stage. Restore a working container with the same image by correcting runtime configuration. Prove that the previously written dummy record survived container replacement.

**Your task**

- Choose which two observations best isolate the fault. Change only runtime configuration; keep the image, API code and migration history.
- Record the corrected result with the earlier dummy record’s ID, then delete only that disposable record using authorised **DELETE /equipment/{id}**. The expected response is 204.

**Acceptance criteria**

- [ ] I can distinguish a startup/migration failure from a published-port error.
- [ ] The corrected API returns ready and reads the same PostgreSQL record after container replacement.
- [ ] I can explain why a record in the removed SQLite container would normally disappear.

**Verify your solution:** Use **docker logs**, **curl -fsS http://127.0.0.1:8000/health** and **python scripts/request.py GET /equipment --expect 200**. Do not include logs that contain connection credentials.

## Finish and reflect

### Core completion checklist

- [ ] I read the starter API with SQLite and PostgreSQL.
- [ ] I built an image and checked its health and equipment list.
- [ ] I switched the running image to the database service over a shared network.
- [ ] I diagnosed a failure and checked persistence after replacement.

**Keep as evidence:** Image tag and build result, two safe readiness observations, the observed network relationship, and a short failure/recovery explanation.

**Save your work:** Check **git status --short** and **git diff**. Stage only **Dockerfile** and **.dockerignore**, commit with a meaningful message and push your branch. Keep .env files untracked.

**Reflection (2–3 sentences):** Which layer owns the schema and rows? Which two differences between your local and cloud databases can still matter when the image is unchanged?

## If you get stuck

### Progressive hints

<details>
<summary>Hint 1 — Recall the concept</summary>

Readiness depends on a database the running process can reach. Build success only establishes the image can be built.

</details>

<details>
<summary>Hint 2 — Narrow the investigation</summary>

Read the first startup failure and compare the networking used by the app and database containers. Compare only the host and port, never the password.

</details>

<details>
<summary>Hint 3 — More specific guidance</summary>

If the database appears from the host but fails in the API container, verify both are on the same user-defined bridge and check the alias actually attached to PostgreSQL.

</details>

### Troubleshooting and recovery

| Problem | Check | Safe next step |
|---|---|---|
| Docker client has no server | **docker version** | Restart your own Codespace if appropriate and ask the tutor to verify Docker-in-Docker if the daemon stays unavailable. |
| Host probe fails | Services Manager status, SQLTools host/port and encoded URL | Confirm the existing service is running and recheck **python -m scripts.check_db**. |
| Database container is not visible | **docker context show**, **docker ps**, extension service details | Ask the tutor to verify the service topology. In a local clone use a tutor-confirmed reachable PostgreSQL instance. Do not start a duplicate Codespace service. |
| Port 8000 is busy | Native Uvicorn terminal and **docker ps** | Stop your own previous app or use another host port, then use that port in every client check. |
| Remote error after build | First startup line and logs | Separate image build, container startup, port publication and DB connection. Retry one correction at a time. |

**Restart or retry:** Stop/remove your own named API containers. Leave the managed service and its data intact. Disconnect its exercise-only bridge after the lab only if you added it and no local work relies on that network.

**Minimum catch-up route:** Run and test the starter, apply migrations to PostgreSQL, then build once and verify health and a record through the image. Complete the diagnosis before moving to the full cloud checks.

**Accessibility or environment alternative:** Use terminal checks and the textual network explanation. If Docker networking is unavailable, prove the engine switch with the native process, trace the container topology and finish the Docker proof in a tutor-verified environment.

## Optional extension

Try a disposable named volume mounted at the directory that contains a SQLite database. Apply the existing migration and see whether a dummy record survives **container removal**. Name which object now owns storage.

## What comes next?

Your cloud service uses the same Dockerfile. Render provisions a separate PostgreSQL service and supplies a different runtime URL.

---

> **AI use:** Follow the module’s current GenAI guidance and the [lab Copilot instructions](.github/copilot-instructions.md). Keep credentials and personal data out of tools and evidence.
