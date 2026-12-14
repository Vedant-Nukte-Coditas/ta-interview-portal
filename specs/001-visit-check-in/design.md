# Design: Visit Check-in

Builds on [design-system.md](../design-system.md). Spec: [spec.md](./spec.md).

Roles: admin, TA member. Interviewers never see these screens.

## Screens

1. Check in (form)
2. Assign or change interviewer (inline on a waiting visit)
3. Interviewers (list + add/edit sheet)

## 1. Check in

Route: `/check-in`. Primary action: **Check in**.

```text
PageHeader: "Check in a candidate"
+-------------------------------------------+  +----------------------------+
| Card: Candidate                           |  | Card: Today                |
|  Email*  [priya@mail.com            ]     |  |  On site        6          |
|          "Returning candidate - details   |  |  Waiting        2          |
|           filled from 02 Dec visit"       |  |  In interview   4          |
|  Name*   [Priya Shah                ]     |  |  [Open live view ->]       |
|  Phone*  [+91 98...                 ]     |  +----------------------------+
|  Role*   [Senior Frontend Engineer  ]     |
|                                           |
| Card: Interviewer (optional now)          |
|  [InterviewerCombobox             v]      |
|  "Needed before the interview starts"     |
|                                           |
|                     [Cancel] [Check in]   |
+-------------------------------------------+
```

- Two-column layout at 1280+: form card (8 cols) and a small "Today" summary card (4 cols). Single column below 1024.
- **Email first.** On blur, look up the candidate. If found, fill name and phone and show a sky-tinted caption with a `History` icon: "Returning candidate. Details filled from <date> visit." Fields stay editable.
- Role is a free-text input with suggestions from roles already used (Command list under the input).
- Interviewer is optional at check-in and uses the shared `InterviewerCombobox` (active interviewers only).
- **Already on site (409):** inline destructive `Alert` above the form: "Priya Shah is already on site (checked in 10:42)." with a link "View in live view". The form keeps its values.
- **Success:** toast "Priya Shah checked in", form resets, focus returns to Email so the next candidate can be entered straight away.
- Keyboard: Enter submits from any field; tab order Email, Name, Phone, Role, Interviewer, Check in.

## 2. Assign or change interviewer

Shown wherever a waiting visit appears (live view card menu, visit sheet).

- Popover anchored to the "Interviewer" field: `InterviewerCombobox` + **Save**.
- Not assigned yet: amber caption "No interviewer yet" on the visit, and the Start interview button (module 002) is disabled with tooltip "Assign an interviewer first".
- After the interview starts the field shows the name with a `Lock` icon and tooltip "Locked once the interview started". No edit control.
- Refused because the interview just started (race): inline error in the popover "The interview has started, so the interviewer is locked." and the view refreshes.

## 3. Interviewers

Route: `/interviewers`. Primary action: **Add interviewer**.

```text
PageHeader: "Interviewers"                          [+ Add interviewer]
Tabs: Active (12) | Deactivated (3)        [Search name or email   ]
+--------------------------------------------------------------------+
| Name            Email                 Status         Added    ...  |
| Arjun Mehta     arjun@co.com          Active         3 Nov     :   |
| Neha Rao        neha@co.com           Invite pending 12 Dec    :   |
+--------------------------------------------------------------------+
```

- `DataTable` with search. Status uses `AccountStatusBadge` (Active, Invite pending, Deactivated).
- Row menu (`:`): Edit, Resend invite (only while pending), Deactivate or Reactivate.
- **Add / Edit** opens a right `Sheet`: Name, Email. Add caption: "They will get an invite email to set a password." Edit caption when email changes: "This also changes their login email. Their password stays the same."
- Duplicate email: field error "Another interviewer already uses this email."
- **Deactivate** goes through `ConfirmDialog`: "Deactivate Arjun Mehta? They can no longer sign in or be picked for new interviews. Past visits keep their name." Confirm: **Deactivate** (destructive).
- **Reactivate** needs no confirm; toast "Arjun Mehta reactivated".
- No delete action anywhere.

## States

| State | Treatment |
|-------|-----------|
| Interviewer list empty | `EmptyState` with `UserPlus` icon: "No interviewers yet" / "Add one so TA can assign interviews." + Add interviewer |
| No active interviewers in combobox | Combobox empty row: "No active interviewers" + link to Interviewers |
| Loading list | 6 skeleton rows |
| Candidate lookup in progress | Small spinner inside the Email input, right side |

## Done when

- [ ] Check-in works fully by keyboard in under a minute.
- [ ] Returning candidate pre-fill and 409 alert match the layouts above.
- [ ] Interviewer locked state shows the lock icon and tooltip.
- [ ] Only shared components from the design system are used.
