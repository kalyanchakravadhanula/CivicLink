# Explaining CivicLink

## 30-second answer

"CivicLink is a role-based civic complaint platform. A citizen reports a problem,
the system routes it to the right department in the right district, staff resolve
it with photo proof, the citizen confirms, and government authorities monitor
their own area and are alerted when deadlines are missed."

## Who can do what

| Level | Roles | Can do | Sees |
| :--- | :--- | :--- | :--- |
| Citizen | CITIZEN | Register, file, edit before assignment, upvote, appeal, rate | Own and public complaints |
| Field | FIELD_EMPLOYEE | Work, upload proof, resolve | Tasks assigned to them |
| Officer | OFFICER | Accept, reject with reason, send field worker, resolve | Own department in own district |
| Official | DEPT_HEAD | Assign and reassign, plus officer actions | Own department in own district |
| Official | AUTHORITY (Municipal Commissioner) | Oversight, directives; the API also allows status changes | Own district |
| Authority | DISTRICT_AUTHORITY (Collector, SP) | View, directives | Own district |
| Authority | REPRESENTATIVE (MLA) | View, directives | Own constituency |
| Authority | MINISTER | View, directives | Own portfolio department, statewide |
| Authority | HIGHER_AUTHORITY (Chief Secretary, DGP) | View, directives | Statewide |
| Authority | DEPUTY_CM, CHIEF_MINISTER | View, directives | Statewide |
| Technical | ADMIN | Manage accounts, full application access | Everything |

Authorities do not edit a complaint's status. They direct; departments act.
Police appear as authority accounts (SP, DGP) only; there are no police field
roles, because civic complaints here are resolved by civic departments.

## How a complaint moves

    SUBMITTED > AI_ANALYZED > ASSIGNED > IN_PROGRESS > FIELD_WORK > RESOLVED > CLOSED
    Branches: REJECTED, ESCALATED, REOPENED, CITIZEN_FEEDBACK

Sending a field worker directly moves the ticket to FIELD_WORK. Allowed moves are
listed in `complaints/services.py` (`VALID_TRANSITIONS`); anything else is refused.
Every change writes a timeline row.

## Likely questions

**How is a complaint routed?**
By rules. The category chooses the department and the selected area chooses the
district (`complaints/routing.py`). The ML model only suggests.

**Why not let AI route it?**
The training set is very small. Rules are predictable and explainable.

**What exactly is the AI?**
* Priority: safety keywords first, otherwise TF-IDF + logistic regression
  (21 training sentences).
* Department suggestion: TF-IDF + logistic regression (42 sentences).
* Duplicate detection: TF-IDF + cosine similarity.
* Sentiment: word lists.
* Chatbot: fixed knowledge base; Gemini only if a key is configured.

**How accurate is it?**
On 20 unseen sentences written for this project: department 17/20 (85%),
urgent / not urgent 15/20 (75%). This is a small test, not a benchmark. Photos
are stored, not analysed.

**How is security handled?**
Passwords are stored hashed. Login returns a JWT. The server checks role, area
and ownership on every request, so hiding a button is not the protection. Public
registration can only create citizens. Disabling an account stops its access.

**How are deadlines calculated?**
From the department's standard hours and the priority: critical at most 12 h,
high at most 24 h, medium the standard, low twice the standard
(`calculate_sla_deadline`). The overdue check runs when dashboards and lists load.

**Is it real time?**
Notifications use a WebSocket, with a 10-second refresh as backup. Dashboards
refresh every few seconds.

**Static and dynamic?**
Public pages such as About and Help are mostly fixed content. Dashboards, City
Pulse and complaints come from the database.

**Why Django, React and SQLite?**
Django gives authentication, an ORM and migrations. React suits several
role-specific screens. SQLite needs no setup; the same code can use PostgreSQL
by setting `DATABASE_URL` (not yet tested here).

**Main database tables?**
User, AuditLog, Jurisdiction, Location, Department, Complaint, ComplaintTimeline,
ComplaintEvidence, ComplaintVote, ComplaintFeedback, Notification, SLARule.
(SLARule exists for configuration; deadlines currently use department hours.)

**Limitations?**
Small ML training data, no image analysis, English only, in-app notifications
only (no SMS or email), in-memory WebSocket layer, no scheduled background job,
not deployed or load tested, not connected to any government system.

**Future work?**
Larger real dataset, SMS and email, regional languages, mobile app, scheduled
escalation, Redis and PostgreSQL deployment, image-based severity.

## Where to look in the code

| Topic | File |
| :--- | :--- |
| Roles | `backend/accounts/models.py` |
| Who sees what | `backend/accounts/services.py`, `permissions.py` |
| Complaint API | `backend/complaints/views.py` |
| Status rules and deadlines | `backend/complaints/services.py` |
| Overdue escalation | `backend/sla/services.py` |
| AI | `backend/aiengine/` |
| Screens by role | `frontend/src/pages/` |
