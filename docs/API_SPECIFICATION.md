# API reference

Base path `/api/`. Send `Authorization: Bearer <access token>` unless marked public.
Access tokens last 60 minutes, refresh tokens 7 days. Login and registration are
rate limited (60/min in development, 10/min with `DEBUG=False`).

## Accounts `/api/accounts/`
| Method and path | Who | Purpose |
| :--- | :--- | :--- |
| POST `token/`, `token/refresh/` | public | Sign in, renew |
| POST `register/` | public | Create a citizen |
| GET, PATCH `me/` | signed in | Own profile |
| POST `me/password/` | signed in | Change password |
| GET `staff/` | signed in | Staff list for assignment |
| GET, POST `users/`; `users/<id>/` | admin | Manage accounts |
| POST `users/<id>/action/` | admin | suspend, activate, disable, reset_password, force_password_change |
| GET `users/inventory/export/`, `audit-logs/`, `admin-overview/` | admin | Records |

## Complaints `/api/complaints/`
| Method and path | Purpose |
| :--- | :--- |
| GET `/` | List limited to the caller's scope (`search`, `ordering`, `page`, `page_size` up to 500) |
| POST `/` | File a complaint (title, description, category, location) |
| GET `<id>/` | Detail with timeline, photos, feedback |
| GET `public/` | Public feed |
| PATCH `<id>/edit/` | Complainant edit before assignment |
| POST `<id>/assign/` | Head or officer: `officer_id`, `field_employee_id` |
| POST `<id>/update_status/` | `status`, `remarks` (15+ characters to reject or reopen) |
| POST `<id>/upload_evidence/` | Photo, 5 MB at most |
| POST `<id>/directive/` | Authority: `message`, 10 to 500 characters |
| POST `<id>/vote/` | Toggle upvote |
| POST `check_duplicates/` | Similar open complaints |

There is no generic update or delete for complaints.

## Other
| Path | Purpose |
| :--- | :--- |
| `locations/`, `locations/hierarchy/`, `locations/jurisdictions/` | Areas (public read, admin write) |
| `departments/` | Departments |
| `feedback/` | Rating; submitting closes the ticket |
| `voting/` | Votes |
| `notifications/`, `<id>/mark_read/`, `mark_all_read/` | In-app notifications |
| `analytics/city-pulse/` | Public totals |
| `analytics/overview/`, `authority-dashboard/`, `leadership-dashboard/`, `trends/`, `hotspots/`, `export/` | Scoped oversight data and CSV |
| `sla/rules/`, `sla/check-breaches/` | Deadline rules, overdue scan |
| `ai/predict-priority/`, `suggest-department/`, `check-duplicates/`, `sentiment/`, `clusters/`, `anomalies/`, `forecasting/` | ML helpers |
| `moderation/check/` | Content check |
| `chatbot/query/` | Civic helper |
| WebSocket `/ws/civic/user/?token=<access>` | Private notification channel |
