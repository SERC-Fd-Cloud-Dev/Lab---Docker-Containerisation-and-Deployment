# Exercise 3 — Automate, smoke test and recover an exact release

Extend the CI for your deployed Equipment Status API. A deploy is complete for this exercise when a tested commit is live, its public behaviour passes smoke checks, and you can recover a known working revision with the existing data.

**Estimated time:** 50 minutes of class work, with cloud build and recovery waits carried into review if needed  
**Work:** Individual  
**Prerequisites:** Exercises 1–2, your own working Render service and retained record ID, pytest and GitHub Actions basics  
**Starting point:** .github/workflows/ci.yml, scripts/deploy_render.py, pytest.ini and tests/smoke/test_health.py  
**What you will produce:** A controlled deploy gate, your own smoke assertions and a recovery record with full release IDs

[Back to the lab overview](README.md) · [Manual deployment catch-up](exercise-2.md)

## Learning outcomes

1. Gate a source-based deployment on test and image-build success and verify that the requested commit became live.
2. Check readiness, data, authorisation and release identity using real HTTPS requests.
3. Diagnose a failed operational check and recover a compatible release while retaining database data.

## Before you start

### Key idea

~~~mermaid
flowchart TD
    T["Run deterministic tests"] -->|pass| B["Build Docker image"]
    B -->|pass on main| D["Trigger tested commit"]
    D --> W["Wait for deploy ID and matching live SHA"]
    W -->|live| S["Run HTTPS smoke tests"]
    T -->|fail| X["Stop and inspect"]
    B -->|fail| X
    W -->|wrong SHA or failure| X
    S -->|fail| R["Diagnose and recover if needed"]
~~~

Your runner checks that the image builds. Render rebuilds from the same Git revision and its source Dockerfile. A registry-backed release can instead move a single image digest through environments. A successful trigger only means Render accepted work. A smoke test is a small real HTTP check of the running release, including its network and runtime configuration.

### Check your starting environment

1. Locate your last known working **full** SHA and save the ID of the record retained from Exercise 2. Check the read now. Auto-Deploy should be **Off** in Render. Use only your learner service.
2. Read the existing **test** job in **.github/workflows/ci.yml**. It runs **python -m pytest -q** for deterministic unit/integration tests. **pytest.ini** deliberately keeps opt-in live tests out of ordinary CI.
3. Confirm Actions access for your learner repo. Plan three sensitive entries for the controlled workflow. Configure each under **Settings → Secrets and variables → Actions** when the relevant job is ready. Keep values out of command text, notes and code.

| Entry | Kind and use |
|---|---|
| RENDER_DEPLOY_HOOK_URL | Secret, trigger only this Render service |
| RENDER_API_KEY | Secret, read this deployment’s status through the Render API. Use a key from the teaching workspace/account with only the access needed. |
| SMOKE_TEST_API_KEY | Secret, your Equipment Status write key for the authorised check |
| SMOKE_TEST_BASE_URL | Repository variable, your public HTTPS service origin |
| EXPECTED_RELEASE | Job/test environment value, the exact full SHA that passed the gate |

**Initial checkpoint**

- **Run or inspect:** **python -m pytest -q** and **python -m pytest --collect-only -q**. Read your own record and compare the live release shown in /status with the working revision.
- **Expected result:** Local tests run without credentials and collect no live smoke file. Your retained ID is readable.
- **Why this matters:** A recovery needs a known target and evidence from before the change.
- **If it differs:** Restore the setup from Exercise 2 first. Keep a local or case-analysis record if cloud access is still pending.

> **Environment help:** [Using your Cloud Development Codespace](README-codespace.md) · [Render deploy hooks](https://render.com/docs/deploy-hooks) · [GitHub Actions deployment](https://docs.github.com/en/actions/use-cases-and-examples/deploying/deploying-with-github-actions)

## Part 1 — Guided walkthrough

**Goal:** Interpret the exact-commit gate and run one working health smoke test.

1. **Understand** **needs** in Actions lists prior jobs that must succeed. **if** restricts a step/job to a controlled event. This smaller example illustrates a dependency between two harmless jobs:

~~~yaml
jobs:
  prepare:
    runs-on: ubuntu-latest
    steps:
      - run: echo "Prepared"
  inspect:
    needs: prepare
    runs-on: ubuntu-latest
    steps:
      - run: echo "Preparation passed"
~~~

2. **Predict** If the first job fails, predict what happens to **inspect**. If a deploy hook replies 200 while the previous release still serves traffic, predict which test can catch the mismatch.
3. **Do** Open **scripts/deploy_render.py** and trace how it sends **ref** with the tested full SHA, captures the deploy ID, then checks that specific deploy through the Render API. Inspect the equality check of **commit.id** and the **live** status. The hook HTTP 202 case gives no ID, so check Events for an overlapping deploy. The helper fails closed and does not re-trigger a deployment with an uncertain outcome.
4. **Do** Run the supplied health smoke against your public service:

~~~bash
export SMOKE_TEST_BASE_URL='https://your-equipment-service.onrender.com'
python -m pytest -q tests/smoke/test_health.py
~~~

   The fixture sends bounded HTTPX requests. It retries transient readiness responses for a short cold-start window, then asserts the exact status and DB field. Ordinary unit/integration tests still use local fixtures.

### Checkpoint 1

- **Check:** Observe a successful readiness smoke and inspect **/status** separately.
- **Expected:** The health test passes when readiness is 200. It gives no information about which SHA is serving.
- **Explain:** What would the old healthy release do while the next image was building?
- **If stuck:** Verify you used the public HTTPS origin with no path suffix. Look at Render Events and the health test’s assertion.

## Part 2 — Guided application

**Goal:** Extend the existing workflow safely, while keeping the student implementation yours.

1. In **.github/workflows/ci.yml**, add an image-build job that depends on **test** and checks out the same workflow commit. Use the root context and your image tag. A runner image build command can use the same form as **docker build -t equipment-api:ci .**. Let it run on PRs without Render credentials.
2. Add a deploy job dependent on image build. Restrict it to a **push** on **refs/heads/main**. The context values **github.event_name**, **github.ref** and **github.sha** identify the event, branch and tested commit. Use read-only repository permissions. Serialize runs for the same branch and allow a running deployment to finish so its checks do not overlap with another release in your workflow.
3. Check out the same revision, set up Python 3.14 and install runtime requirements. The deploy step runs **python scripts/deploy_render.py**. Pass **EXPECTED_RELEASE** from **github.sha** and map the hook and API secrets into this step’s environment using Actions’ **secrets** context. Keep secrets out of PR jobs and stop if a gate or deploy check fails. Wait for Render’s intended **Live** event; do not start another manual deploy while the job runs.

### Checkpoint 2

- **Check:** Inspect your GitHub run for a PR and for a controlled main-branch release. Open Render Events and match the deployment to the full GitHub SHA.
- **Expected:** PRs can test and build; the deploy job is skipped. On main, a failed gate also skips deployment. Only a successful live check leads to smoke verification.
- **Explain:** Which part proves the tested source revision and which part proves readiness from outside?
- **If stuck:** Inspect job dependencies, conditions and environments before touching keys. Check free build usage and Render Events after a hook timeout or HTTP 202.

## Part 3 — Supported practice

**Goal:** Add smoke tests of the deployed service and wire them into the controlled run.

**Requirements**

- Create **tests/smoke/test_release.py** using **live_api** from **tests/smoke/conftest.py**. Add assertions for the full expected SHA in **/status**, DB up, healthy/degraded status, list type and meaningful record shape. For your recovery run pass the prior SHA deliberately via **EXPECTED_RELEASE**. Keep app API version and commit distinct.
- Add an unauthorised **POST /equipment** with a valid uniquely named dummy record. Verify 401 and that a follow-up list contains no new matching record.
- Verify the authorised control with your own independently chosen dummy record. Use **SMOKE_TEST_API_KEY** only for authorised requests. Check 201 and public read back. Clean up the created ID in **finally**, where cleanup runs even if a later assertion fails. If cleanup fails, report it and remove just that record manually. Track the separate persistence record across redeploy.
- Check **/weather** and **checks.external_api**. Treat consistent degradation and the controlled 503 as optional service unavailability. A claimed healthy upstream with malformed data or unexpected errors needs investigation. Since the two calls are separate, allow one bounded recheck if availability appears to change between them.
- Add a smoke job or step that runs after the successful deploy wait. Pass **SMOKE_TEST_BASE_URL**, **EXPECTED_RELEASE** and the separate smoke key to it, and explicitly collect **tests/smoke**. Give each job a sensible timeout.

**Suggested milestones:** Introduce and run the assertion for release first. Then add access/data checks. Re-run the full live suite when the deployment finishes and check the Events SHA against the reported release.

### Checkpoint 3

- **Check:** Run **python -m pytest -q tests/smoke** with the runtime values set. Start with the correct SHA, then provide a deliberately different full SHA locally to demonstrate a failing release assertion without deploying any bad code.
- **Expected:** The suite reports the correct release and expected behaviour. The incorrect expected SHA produces a failed assertion even while readiness stays green.
- **Explain:** Which checks would still pass on an older, otherwise healthy release?
- **If stuck:** Check URL origin, the SHA visible from /status, and whether the correct scope supplies the smoke key.

## Part 4 — Partially independent task (required)

**Challenge:** Add one further meaningful assertion or edge case, then recover and verify the known working release.

**Your task**

- Choose a signal the earlier tests miss. Examples of inputs to reason about include an invalid status or a read of a missing record. Work out the expected observation from the documented endpoint contract and justify it.
- Explain the deliberate wrong-SHA incident or diagnose one additional [practice case](examples/diagnostic-cases.md). State whether recovery is appropriate. A temporary external outage alone calls for investigation and observation, while the core may still serve.
- On your own service and with no schema change, use Render Events to roll back to the known working deploy if available, or use **Manual Deploy → Deploy a specific commit** and select the working SHA. Keep Auto-Deploy off. Wait for Live, pass the known SHA into the smoke tests and confirm the retained record is still present. If the known working SHA is already live, make a second compatible release first, or coordinate a tutor-approved rehearsal using your service history.
- Delete your standalone persistence record only after verification. Remove local temporary secret exports when finished.

**Acceptance criteria**

- [ ] My extra assertion is checkable and covers a meaningful behaviour.
- [ ] A failed gate or wrong SHA is identified before declaring success.
- [ ] The recovered service matches the prior full SHA and reads the same record. If cloud access is pending, my case analysis and local checks are clearly labelled.

**Verify your solution:** Use Actions, Render Events, **GET /status**, **python -m pytest -q tests/smoke** and the retained record read. Compare Git source, deployed commit and HTTP evidence.

## Finish and reflect

### Core completion checklist

- [ ] PRs can check code without touching the deployment.
- [ ] The controlled run gates deployment on test and image build success and waits for its exact release.
- [ ] I verified real HTTP functionality and protection.
- [ ] I traced an operational failure and recorded recovery and persistence evidence.

**Keep as evidence:** Workflow commit, run URL, full candidate/recovery SHAs, redacted smoke summary and retained record ID before/after recovery.

**Save your work:** Stage your workflow and smoke files only. Commit, push and inspect the diff before merging to your own main, as that triggers your controlled workflow.

**Reflection (2–3 sentences):** What would have passed if your newest deploy had never reached Live? In which schema-change case would you stop before using rollback?

## If you get stuck

### Progressive hints

<details>
<summary>Hint 1 — Recall the concept</summary>

Name the gate you can already prove. Separate acceptance by the provider, deployment completion and outside-in HTTP evidence.

</details>

<details>
<summary>Hint 2 — Narrow the investigation</summary>

Compare the SHA from Actions, the deploy ID in Render Events and the release from the live status response.

</details>

<details>
<summary>Hint 3 — More specific guidance</summary>

On a green /health with an unexpected release, test the actual /status value before changing code or retrying a deploy. Check whether an overlapping or pending deployment is already in progress.

</details>

### Troubleshooting and recovery

| Symptom | What to inspect | Safe next step |
|---|---|---|
| Deploy skipped | Test/image results and branch context | Fix the failing prerequisite or use your controlled main event. |
| Hook accepted without ID | Events and overlapping deploy policy | Wait and inspect. Never assume the current live release is the candidate. |
| Live but smoke fails | SHA, public URL, auth, response contract | Diagnose one failing assertion. Recover the last compatible revision if necessary. |
| Rollback unavailable | Service plan and prior deploy history | Redeploy a specific known compatible commit, with Auto-Deploy off. |
| Row missing after recovery | Same database URL and existing record ID | Restore the runtime configuration if it changed. Avoid deleting or resetting tables. |

**Restart or retry:** Keep the previous SHA and data intact. If you used your own disposable resources, retain them only for the agreed review, then remove them through Render once the tutor confirms they are no longer needed.

**Minimum catch-up route:** Prove local readiness and a shipped SHA assertion on a loopback service first. For that test opt in with **SMOKE_ALLOW_HTTP_LOOPBACK=1** and point **SMOKE_TEST_BASE_URL** at your local origin. Run the real main/deploy/recovery steps once live access is available.

**Accessibility or environment alternative:** Use text logs and HTTP output with the pipeline description. The case file gives a diagnostic exercise when provider access is unavailable.

## Optional extension

Design a path that builds one image and deploys its registry digest. Explain what you would record to show the exact artifact tested is the one running.

## What comes next?

Apply the same runtime configuration and smoke reasoning to the [two-service homework](https://github.com/SERC-Fd-Cloud-Dev/Homework---Movie-Guessing-Game-Deployment).

---

> **AI use:** Follow the module’s current GenAI guidance and the [lab Copilot instructions](.github/copilot-instructions.md). Keep credentials and personal data out of tools and evidence.
