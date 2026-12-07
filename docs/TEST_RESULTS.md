# Test results

Run on Linux with Python 3.13, Django 5.2.

## Automated tests
`python manage.py test` : **109 tests, all passed** (92 from the earlier version
plus 17 for governance scoping, routing, directives, escalation and fixes).

## Browser walkthroughs (Chromium, 5 December 2026)
Passed: citizen registration; filing with a photo; head assignment; officer
dispatching a field worker; accept, reject and resolve by an officer; proof photo
and resolve by a field worker; citizen confirmation and closing; appeal of
resolved and rejected tickets; minister directive; authority dashboards; overdue
marking; ticket tracking; admin create, reset password and disable; separate
logins in separate tabs; data kept after a server restart; dashboards at phone
width (390 px).

Also passed: a `DEBUG=False` run under Daphne, including the WebSocket.

## Not tested
`run_app.bat` on a real Windows machine, the Docker image, PostgreSQL, map tiles
(the test machine had no internet for them), load or performance, other browsers.

## ML check
`python manage.py evaluate_ai` : department 17/20, urgency 15/20, on 20
sentences written for this project.
