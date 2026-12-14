# TA Interview Portal - Module Map

Source: [requirements.md](../requirements.md)

The portal is split into six modules. Each module has its own spec sheet (`spec.md`) and UI design doc (`design.md`). All design docs build on the shared [design system](design-system.md).

| # | Module | Spec | Plan | Tasks | Design | Purpose |
|---|--------|------|------|-------|--------|---------|
| 001 | Visit Check-in | [spec](001-visit-check-in/spec.md) | [plan](001-visit-check-in/plan.md) | [tasks](001-visit-check-in/tasks.md) | [design](001-visit-check-in/design.md) | Check a candidate in, record who they are, the role and the interviewer; maintain the interviewer list |
| 002 | Interview Timer & Extensions | [spec](002-interview-timer/spec.md) | [plan](002-interview-timer/plan.md) | [tasks](002-interview-timer/tasks.md) | [design](002-interview-timer/design.md) | Start the 2-hour timer, send reminder emails, apply up to two 15-minute extensions |
| 003 | Visit Checkout & Outcome | [spec](003-visit-checkout/spec.md) | [plan](003-visit-checkout/plan.md) | [tasks](003-visit-checkout/tasks.md) | [design](003-visit-checkout/design.md) | Check a candidate out (by TA or by the system) and close the visit record with its outcome |
| 004 | Live View | [spec](004-live-view/spec.md) | [plan](004-live-view/plan.md) | [tasks](004-live-view/tasks.md) | [design](004-live-view/design.md) | Show everyone currently on site: waiting and in interview |
| 005 | Visit History & Records | [spec](005-visit-history/spec.md) | [plan](005-visit-history/plan.md) | [tasks](005-visit-history/tasks.md) | [design](005-visit-history/design.md) | Visit, candidate and interviewer history; an interviewer's own past candidates; editing closed records; keeping records forever |
| 006 | Login & Accounts | [spec](006-login-accounts/spec.md) | [plan](006-login-accounts/plan.md) | [tasks](006-login-accounts/tasks.md) | [design](006-login-accounts/design.md) | Roles (admin, TA member, interviewer), invites, sign-in, passwords and resets, logout, permissions |

## Visit lifecycle

```text
 Checked in (waiting) --checkout--> Checked out ("left before the interview started")
 Checked in (waiting) --start interview--> In interview --checkout--> Checked out
                                              |
                                  2h limit -> extension 1 (15 min, reminder email)
                                  limit    -> extension 2 (15 min, reminder email)
                                  limit    -> automatic checkout by "system"
```

## Dependencies between modules

- 002 needs a visit created by 001, with an interviewer recorded.
- 003 closes visits started by 002. Automatic checkout is triggered by 002 and carried out by 003.
- 004 reads open visits from 001 and 002.
- 005 reads closed visits from 003.
- 006 comes before every other module: every action needs a signed-in user, and roles decide who can do what. Adding an interviewer in 001 creates an account in 006.
- Timers in 002 never depend on anyone being signed in.

## Requirement traceability

| Requirement line | Module |
|------------------|--------|
| TA checks the candidate in on arrival | 001 |
| Permitted duration is 2 hours | 002 |
| Timer starts when the interview starts, not at check-in | 002 |
| Finished within 2 hours: checked out | 003 |
| Limit crossed: reminder email + 15-minute extension | 002 |
| At most two extensions | 002 |
| After the second extension: checked out regardless | 002, 003 |
| Record candidate name, email, phone, role | 001 |
| Record check-in time and TA member | 001 |
| Record exactly one interviewer | 001 |
| Record interview start time | 002 |
| Record extensions used and reminder email times | 002 |
| Record checkout time and TA member or "system" | 003 |
| Record how the visit ended (4 outcomes) | 003 |
| Candidate leaves before the interview: TA checks them out | 003 |
| Reminder email wording and failed-send handling | 002, 004 |
| Interviewer list: add, edit, deactivate, reactivate, never delete | 001 |
| Candidate identified by email; one open visit per candidate | 001 |
| Interviewer locked once the interview starts | 001 |
| Editable fields after checkout | 005 |
| Roles: admin, TA member, interviewer; candidates never log in | 006 |
| Admins only created at setup; admins manage TA member accounts | 006 |
| Adding an interviewer creates their account and sends an invite; deactivating blocks login | 001, 006 |
| Deactivated user cannot log in | 006 |
| Sign in with email and password; invite and reset links; 24-hour expiry | 006 |
| Logout button; 2 hours idle logout; midnight logout | 006 |
| Interviewer sees own current and past candidates | 004, 005 |
| Interviewer marks own interview finished, which checks the candidate out | 003 |
| Checked out by TA member, interviewer or "system" | 003 |
| Record total time in interview | 003 |
| Live view | 004 |
| Visit history with filters | 005 |
| Candidate history | 005 |
| Interviewer history | 005 |
| Records kept forever | 005 |
| Interviewer recorded before timer can start | 001, 002 |
| TA can edit a record after checkout; edits not logged | 005 |
| No export | 005 |
