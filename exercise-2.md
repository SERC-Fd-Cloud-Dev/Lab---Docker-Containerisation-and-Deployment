# Exercise 2 — Deploy the API and PostgreSQL to Render

Move your Equipment Status container to a public HTTPS service with a managed PostgreSQL database. You will make the two resources work together and gather evidence a basic build log cannot give you.

**Estimated time:** 55 minutes including a 10-minute IaC example. Allow cloud builds to continue while you plan your checks.  
**Work:** Individual  
**Prerequisites:** Exercise 1 image with successful readiness and a DB-backed read, Git and HTTP  
**Starting point:** A Dockerfile, .dockerignore and working app on a commit in your connected learner repository  
**What you will produce:** One Docker web service and one managed database, a redacted check record and one item for the recovery exercise

[Back to the lab overview](README.md) · [Catch up on Exercise 1](exercise-1.md)

## Learning outcomes

1. Trace requests through Render’s HTTPS entry point to the cloud API and the private database.
2. Explain how a declarative Blueprint describes infrastructure and where the Dockerfile fits.
3. Verify readiness, data access and protection on your own deployed service.

## Before you start

### Key idea

~~~mermaid
flowchart LR
    C["HTTP client"] -->|"Public HTTPS"| A["Render Docker web service"]
    A -->|"Internal DATABASE_URL"| D[("Managed PostgreSQL")]
    A -->|"Optional weather request"| W["Open-Meteo"]
~~~

The browser and terminal use the public service URL. The API reaches PostgreSQL through its **internal** connection address in the same region. The image runs your application. Render supplies the listening **PORT** and runtime variables. Managed PostgreSQL keeps the rows when Render replaces the app container.

The same app distinguishes **/health** (readiness of core service) and **/status** (diagnostic dependency details). A failed weather request can coexist with successful database operations.

### Check your starting environment

1. Confirm your Dockerfile, .dockerignore and code are committed and pushed to the deployment branch in **your own** GitHub repository. Use **git rev-parse HEAD** to record the full commit. If you missed class, complete the database/container milestones in [Exercise 1](exercise-1.md).
2. Sign in to Render and link only the GitHub repository you need. Check that your workspace offers the Free web service and Free PostgreSQL plans. Use the same supported region for both resources. Free PostgreSQL expires after 30 days and a workspace can have only one Free database. A Free web service can sleep after idle time. If free capacity is unavailable, use the alternative route below and arrange access with your tutor.
3. Keep your terminal open at the lab root with the requirements installed. Choose a new private teaching API key for this service. Keep this key and the database URL in provider/runtime settings or a private terminal for the checks. Use dummy equipment only.

**Initial checkpoint**

- **Run or inspect:** Find the commit in your GitHub copy. Check that the application binds to 0.0.0.0 and reads PORT in **scripts/start.sh**.
- **Expected result:** The complete build context and the startup script are on the deploy branch.
- **Why this matters:** Render builds from the linked repository; unpushed files are unavailable.
- **If it differs:** Build and run the image from the intended commit locally, then push the required files.

> **Environment help:** See [Using your Cloud Development Codespace](README-codespace.md) and [Render free service limits](https://render.com/docs/free).

## Part 1 — Guided walkthrough

**Goal:** Interpret a small Blueprint example before touching live resources.

1. **Understand** The dashboard records the settings you choose. A Blueprint records the desired configuration in YAML. A reviewable declaration helps reproduce resources and exposes drift from manually changed settings.
2. **Predict** In the example below, work out where **DATABASE_URL** comes from and which value a person must supply.

~~~yaml
# Illustrative fields from a two-resource Blueprint
services:
  - type: web
    name: equipment-api
    runtime: docker
    plan: free
    region: oregon
    branch: main
    dockerfilePath: ./Dockerfile
    healthCheckPath: /health
    autoDeployTrigger: 'off'
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: equipment-db
          property: connectionString
      - key: API_KEY
        sync: false
databases:
  - name: equipment-db
    plan: free
    region: oregon
    ipAllowList: []
~~~

3. **Observe** **fromDatabase** connects the declaration to a named resource. **sync: false** leaves the secret value out of Git. **ipAllowList: []** disallows external database access while internal connections remain possible. Blueprint sync reconciles infrastructure configuration. An app deploy builds and starts a release. Dockerfile defines the image; CI/CD workflow decides when to verify and deliver it.
4. Keep this as an interpretation exercise. Provision manually in Part 2. Render Blueprints, Terraform, Bicep and CloudFormation are different ways of declaring infrastructure.

### Checkpoint 1

- **Check:** Match database, API, secret and readiness path from the diagram to the YAML.
- **Expected:** Two resources in one region, a referenced DB connection and a secret value held outside Git.
- **Explain:** What could change in the dashboard while a Blueprint file stays the same?
- **If stuck:** Read **services** and **databases** separately before following the reference. [Blueprint reference](https://render.com/docs/blueprint-spec)

## Part 2 — Guided application

**Goal:** Provision the two resources manually.

1. In Render choose **New → Postgres** for your own disposable training database. Choose **Free** and record the region and database name. Once available, find the **Internal Database URL** under connection details. Remove default external IP ranges or choose the setting that blocks external PostgreSQL access. Keep the internal connection available.
2. Choose **New → Web Service**, connect your learner repository, select the branch containing the verified Dockerfile and choose **Docker** and **Free**. Leave **Root Directory** blank for this classroom repo, use the default root Dockerfile/build context and choose the database’s region. Set **Health Check Path** to **/health**. Set **Auto-Deploy** to **Off**, using the service’s settings after creation if needed. This lets the next exercise control releases.
3. Add the following environment entries in the dashboard, then create/deploy the web service. Render normally supplies PORT automatically. With no Docker command override, the image starts through its own CMD.

| Entry | Runtime value or role |
|---|---|
| DATABASE_URL | Internal URL of your own database, kept private |
| API_KEY | Your new private teaching write key |
| APP_ENV | production |
| LOG_LEVEL | info |
| PORT | Use Render’s assigned port. The starter reads it. |
| RENDER_GIT_COMMIT | Provided by Render. Leave it managed by the platform. |

4. Look at **Events** and then the deployment/runtime logs. The built image starts, applies the existing Alembic migration, listens on the service port and is checked on **/health**. A failed migration should stop startup. The single-instance exercise uses startup migrations to avoid a separate service step. In a larger system, coordinate schema changes once outside the startup path.

### Checkpoint 2

- **Check:** In your lab terminal use the service’s public HTTPS origin. Replace the illustrative hostname before running:

~~~bash
export BASE_URL='https://your-equipment-service.onrender.com'
python scripts/request.py GET /health --expect 200
python scripts/request.py GET /status --expect 200
python scripts/request.py GET /equipment --expect 200
~~~

- **Expected:** /health reports a reachable DB, the list is JSON, and /status shows the actual applied commit. **healthy** or **degraded** is possible depending on weather availability. Wait for the intended release’s **Live** event before recording evidence.
- **Explain:** Which response tells you the deployed revision? Why do schema success and public read each add evidence?
- **If stuck:** If /health never returns 200, inspect startup migration, DB region/private connection and actual port. A cold start and a configuration failure produce different event/log evidence.

## Part 3 — Supported practice

**Goal:** Verify protected writes and create one persistence record on your service.

**Requirements**

- Use your service’s HTTPS origin. In your shell, read the private Render write key without echoing it, then export it. The helper forwards the key only with **--auth**.
- Try a **valid** request body without a key and confirm a 401 and no new row. Repeat on your service with authorisation; expect 201, then read the assigned record ID and content. Save that ID for Exercise 3. Use a distinctive dummy name such as **Persistence sample A01**.

~~~bash
read -rsp 'Teaching API key: ' API_KEY
export API_KEY
printf '\n'
payload='{"name":"Persistence sample A01","location":"Training yard","status":"operational"}'
python scripts/request.py POST /equipment --expect 401 --json "$payload"
python scripts/request.py GET /equipment --expect 200
python scripts/request.py POST /equipment --auth --expect 201 --json "$payload"
~~~

**Suggested milestones:** Compare the list before and after the denied request, then capture the created ID and its subsequent successful read. Keep one record for the next exercise. Delete any extra disposable records you created.

### Checkpoint 3

- **Check:** Read **GET /equipment/{id}** for your recorded integer ID with no key.
- **Expected:** The denied request created no row. The authorised request produced exactly the intended dummy record.
- **Explain:** Why does a valid body matter for the negative authorisation check?
- **If stuck:** Check which service your client is using, whether the key was sent and whether the request body passed validation.

## Part 4 — Partially independent task (required)

**Challenge:** Decide whether a deployed Equipment Status API is usable from its HTTP behaviour and one diagnostic signal.

**Your task**

- Choose two essential observations and one optional observation. Run them against your service and explain the difference.
- Diagnose one observed issue or select a case from the [practice observations](examples/diagnostic-cases.md). Identify the first failing stage and propose a safe verification step.
- Keep your record for recovery. If using a practice case, label it as case analysis.

**Acceptance criteria**

- [ ] I have HTTPS readiness and data evidence on my service, or I explicitly recorded a local-only catch-up.
- [ ] I can distinguish DB unavailability from degradation of the optional weather feature.
- [ ] I can pair a symptom with one discriminating follow-up check and I retained my own dummy record ID.

**Verify your solution:** Re-run the checks after one correction. Compare response codes, body fields and the active commit in Render Events. Do not put any private URLs, tokens or key values in your notes.

## Finish and reflect

### Core completion checklist

- [ ] I can explain the Blueprint relationship.
- [ ] I deployed the app and connected the managed DB.
- [ ] I checked a denial and a positive write control.
- [ ] I chose and defended operational checks.

**Keep as evidence:** Public API URL, full SHA, redacted results for health/read/denial/create, the retained dummy ID and your failure diagnosis.

**Save your work:** Keep Git commits and your results for the next exercise. The deployment settings live in your Render workspace.

**Reflection (2–3 sentences):** If /health is green and /status reports degradation, what works right now? What test would change your conclusion?

## If you get stuck

### Progressive hints

<details>
<summary>Hint 1 — Recall the concept</summary>

Trace two paths: public client to the web service, then the service to its managed database.

</details>

<details>
<summary>Hint 2 — Narrow the investigation</summary>

Compare build, initialisation and HTTP readiness. Find the earliest one that failed.

</details>

<details>
<summary>Hint 3 — More specific guidance</summary>

If initialisation fails while build passed, compare the selected database plan, region and internal connection setting. If the API is already ready, compare essential and optional checks.

</details>

### Troubleshooting and recovery

| Symptom | What to inspect | Safe next step |
|---|---|---|
| GitHub repo missing | Render integration’s repo access | Authorise only your app repo or use the tutor’s provided environment. |
| Build exits | Dockerfile path/context and build log | Verify the committed build from its root, push the fix, then deploy it. |
| Ready check fails | Migration log, port binding and DB service state | Correct one runtime setting, then watch a fresh deploy and retry. |
| Public wait or 502 | Events and service cold start | Wait for the intended deploy. Avoid repeatedly starting additional builds. |
| Free database/service unavailable | Workspace plan and usage | Do the local and case checks, and arrange the live step in review. |

**Restart or retry:** Redeploy the corrected commit/config for your own service. Leave the database and persistence record in place.

**Minimum catch-up route:** Demonstrate PostgreSQL in your local container, explain the architecture, then complete one manual cloud deploy with health, denied write and persistence-record checks.

**Accessibility or environment alternative:** Use the terminal for HTTP checks and the textual request trace. Use the case file to practise diagnosing without cloud access. Record cloud verification as pending until you complete it.

## Optional extension

In the Render Dashboard, select your own existing app and database and use **Generate Blueprint**. Compare the generated file with the two-resource example. Inspect and sanitise every entry and, if useful, commit the example on a feature branch. Keep it as a review artifact and leave the existing resources untouched. [Blueprint generation](https://render.com/docs/infrastructure-as-code#generating-a-blueprint-from-existing-services)

## What comes next?

Use this service and the retained record to verify an automated release and a recovery to a previously working commit.

---

> **AI use:** Follow the module’s current GenAI guidance and the [lab Copilot instructions](.github/copilot-instructions.md). Keep credentials and personal data out of tools and evidence.
