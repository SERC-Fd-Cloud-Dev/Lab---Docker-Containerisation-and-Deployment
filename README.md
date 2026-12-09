# Lab - Docker, Containerisation and Deployment

Take a supplied Equipment Status API from SQLite to PostgreSQL, package it with Docker, then deploy and verify a specific Git revision on Render.

**Time**: 225 minutes of class time across three exercises  
**Prerequisites**: FastAPI routes, pytest, basic SQLAlchemy/Alembic, Git branches and HTTP requests

[Skip to exercises](#exercises)

---

### Learning Objectives
- Build and run one Docker image with runtime database configuration.
- Deploy a Docker web service and managed PostgreSQL, then check readiness and protected writes.
- Gate a deploy on tests and image build, verify the running revision and rehearse recovery.

---

## Getting Started

<details>
<summary>Option if starting from the template repo</summary>
Use the exercise repository your tutor supplies. If your copy has only the generic template files, obtain the supplied exercise repository before continuing.
</details>

### Option 1: GitHub Codespace (Recommended)
1. Open your lab repository on GitHub.
2. Click Code → Codespaces → Create codespace on main.
3. Wait for the environment to start.
4. Verify you are at the repository root.
5. Follow the exercise instructions in this README.

### Option 2: Local Setup (Clone)
<details>
<summary>Before starting, ensure you have the required tools installed.</summary>
- Runtime(s): Python 3.14.
- Database(s): Python SQLite and your own disposable PostgreSQL connection.
- Other tools: Git, Docker, curl and a terminal with a POSIX-compatible shell.
- Environment variables: copy the supplied example as explained in Exercise 1.
</details>

1. Clone your student repository.
2. Confirm you are at the repository root.
3. Open the folder in VS Code.
4. Follow the exercise instructions in this README.

---

## Exercises

1. [Containerise and configure the API](exercise-1.md)
2. [Deploy the API and PostgreSQL to Render](exercise-2.md)
3. [Automate, smoke test and recover](exercise-3.md)

Cloud access is needed for live deployment evidence. The exercises also include a local route and practice observations for diagnosis.

Continue in the separate [Movie Guessing Game homework](https://github.com/SERC-Fd-Cloud-Dev/Homework---Movie-Guessing-Game-Deployment) when your tutor opens it.

---

## General Tips

- Use your own copy of the repository and your own disposable services.
- Compare the status code, response body and relevant logs before changing a setting.

---

## Submitting Your Work

Keep the exercise checklists, relevant commit IDs and redacted evidence together for your tutor. Keep your connection URL and write key private.

---

> **AI use notice**: Follow the module's current GenAI guidance and the [lab Copilot instructions](.github/copilot-instructions.md). Keep credentials and personal data out of tools, commits and evidence.

Report material issues through [GitHub Issues](https://github.com/SERC-Fd-Cloud-Dev/Lab---Docker-Containerisation-and-Deployment/issues).
