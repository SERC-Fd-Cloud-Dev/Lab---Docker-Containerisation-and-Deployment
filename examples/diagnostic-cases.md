# Practice observations

These are constructed diagnostic cases. Use them if a live fault is unavailable and label your response as case analysis.

| Case | Observations | Your decision |
|---|---|---|
| A | Image build succeeded. Startup exits with “Migration failed”. Render never reaches readiness. | Which prospective change or check would discriminate between a network and credentials problem? |
| B | /health 200 with database up. /status 200 with external_api down. /equipment 200 with the expected record. /weather 503. | Which action should still work? Is an app rollback a justified first response? |
| C | Tests failed in CI. The latest entry in Render Events is yesterday’s successful deploy. | Which event do you expect for the candidate commit? What would cause the gate to reopen? |
| D | Render reports a live deployment. /health and the list pass. /status shows the earlier commit, while the smoke run expects the candidate. | Which evidence rules out declaring success? What should you inspect first? |
| E | After recovery /status shows the earlier commit and /equipment/{id} still serves the original dummy row. | Which component changed? What would you need to show actual database restoration? |

For one case, record the first failed stage, the expected versus actual result, one safe check and what evidence would make you change your diagnosis.
