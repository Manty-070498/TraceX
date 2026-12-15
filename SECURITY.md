# TraceX security notes

## Running the security checks

From a clean checkout with the project dependencies installed, run these commands in the project root.

~~~sh
python tools/package_release.py --check-tracked
python -m pip check
python -m pytest -q tests/test_access.py tests/test_hardening.py tests/test_security.py tests/test_copilot.py tests/test_deploy.py
~~~

The first command compares the Git index file names with the release manifest and scans working-tree files. Review the staged diff separately. The second checks Python dependency consistency. The tests use synthetic fixtures and mock cloud requests. They require no live API key.

### What the results mean

The [OSV](https://osv.dev/) review queried locked package names and versions. New advisories can appear after the scan. It did not cover the operating system or Docker base images. The isolated candidate run checked its backend and migrations against the source reviewed at that time. It did not certify a live deployment. Repeat runtime checks after application or image changes.

## Before publishing

Use the clean repository. Review staged changes and run python tools/package_release.py --check-tracked after staging. CI checks the files already pushed, so run the local check first. A release manifest cannot detect secrets in older commits. Keep real records out of sample files. Do not paste credentials into Copilot. Its pattern filters are partial and do not erase existing history.

## Deployment

This is a local training application for a trusted Windows workstation. Bind the dashboard to loopback on port 8001. Do not expose the HTTP service to a network. The administrator API supports Basic authentication for local scripts. Browser sessions are held in process memory for up to eight hours. Restarting the app clears sessions.

Ten failed attempts within a minute trigger a shared cooldown for new logins and authenticated scripts on the single local process. Wait a minute before retrying. Existing browser sessions remain available. The optional accounts use randomly generated passwords. Resetting or disabling an account invalidates its previous browser sessions on their next request.

Keep credentials, backups, reports and real evidence private. Backups contain sensitive records and account digests. Store them on protected storage. Audit entries record selected actions and HTTP outcomes. Database administrators can edit them. This is not a tamper-proof audit trail.

Cloud chat sends questions and recent context to Groq. Keep private data out of prompts. Use the local sample workflow if you do not want to use cloud chat. Rotate any API key previously pasted into a chat or exposed in a screenshot.

Report issues privately to the project maintainer with reproduction steps and synthetic records. Never attach live logs or credentials. The release scanner checks selected patterns and known local secret values. Manually inspect the source and Git history before sharing.

