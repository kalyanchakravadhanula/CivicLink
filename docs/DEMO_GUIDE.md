# Demo guide

Set CIVICLINK_DEMO_PASSWORD in your local environment before creating demo accounts. Keep the password private.

## Before the evaluation

1. Run `run_app.bat` on the laptop you will use, at least a day early.
2. Register one citizen (for example `asha.citizen`).
3. Do the whole walkthrough below once.
4. Keep the internet on so maps load.

Each browser **tab** keeps its own login. Open one tab per role and switch
between them. Log in on the card named in the table.

## Main walkthrough (about 8 minutes)

| # | Account | Login card | What to do |
| :-: | :--- | :--- | :--- |
| 1 | your citizen | Citizen | File a complaint: category Streetlight, area "Udaya Colony, Suryanagar", attach a photo, **File Complaint**. Note the ticket number. |
| 2 | `head.elec.suryanagar` | Department Head | The ticket is waiting. **Assign**, choose the officer, **Dispatch**. |
| 3 | `officer.elec.suryanagar` | Officer / Field | In "Send field worker..." pick **Devansh Bhavanam** (that is `field1`). |
| 4 | `minister.elec` | Senior Authority | "Needs Your Attention", **Open & Direct**, write a directive, **Send Directive**. |
| 5 | `field1.elec.suryanagar` | Officer / Field | The task is in the work queue. **Upload Proof Photo**, then **Mark Resolved**. |
| 6 | citizen tab | - | The status changes by itself. **Confirm Resolution & Close**, give a rating, **Confirm & Close Ticket**. |
| 7 | `cm` | Senior Authority | Statewide figures, charts, CSV export. |
| 8 | `admin` | Technical Admin | Create a staff account, reset a password, disable it. |

## Showing that routing and scoping are real

* `head.elec.krishnaveni` does **not** see the Suryanagar ticket.
* `minister.road` does **not** see a streetlight ticket.
* `collector.suryanagar` and `mla.suryanagar1` see only their own area.

## Showing overdue escalation

File a new complaint, then in a terminal inside `backend`:

    ..\.venv\Scripts\python manage.py make_overdue CLK-XXXXXXXX

Refresh a dashboard (the check runs at most every 20 seconds). The ticket is
marked overdue and the head, commissioner, collector, SP and minister are
notified. Say plainly that this command only shortens the wait for the demo.

## Showing other branches

* **Reject:** head assigns, officer presses **Reject Assignment** (15+ characters).
* **Reopen:** citizen opens a resolved, closed or rejected ticket and appeals.
* **Persistence:** stop the server, start it again, log in; everything is there.

## If something goes wrong

| Problem | Fix |
| :--- | :--- |
| "Wrong role" or login fails | Click the correct login card first |
| A password was changed | `python manage.py setup_civiclink --reset-passwords` |
| Port 8000 busy | Close the other CivicLink window |
| Blank map | No internet |
| Warning about a similar complaint | Duplicate detection; press **Submit Anyway** |
