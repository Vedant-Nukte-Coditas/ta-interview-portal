# Design: Visit History & Records

Builds on [design-system.md](../design-system.md). Spec: [spec.md](./spec.md).

Roles: admins and TA members see everything. Interviewers see "My history" only. There is no export button anywhere.

## Screens

1. Visit history (table + filters)
2. Visit record (sheet, with edit)
3. Candidate history
4. Interviewer history
5. My history (interviewer)

## 1. Visit history

Route: `/history`. No primary button (nothing is created here).

```text
PageHeader: "History"
Tabs: Visits | Candidates | Interviewers

FilterBar: [Date: Last 7 days v] [Candidate...] [Interviewer v] [Role v] [Outcome v]  Clear (2)
+-------------------------------------------------------------------------------+
| Candidate          Role            Interviewer   Checked in   Time    Outcome |
| (PS) Priya Shah    Sr Frontend     Arjun Mehta   12 Dec 10:42 2h 08m  [amber] |
|      priya@mail                                                               |
+-------------------------------------------------------------------------------+
                                                     Showing 1-25 of 312  < >
```

- `FilterBar` sticks under the page header while scrolling. The date range uses `DateRangePicker` with presets and filters by check-in date. Default: Last 7 days.
- Filters live in the URL query, so a filtered view can be bookmarked or shared.
- Columns: Candidate (`CandidateCell`, email as second line), Role, Interviewer (deactivated interviewers in muted text with a `CircleSlash` icon), Checked in, Time in interview (`—` when the candidate left before the interview), Extensions (`ExtensionDots`, hidden below 1280), Outcome (`OutcomeBadge`).
- Sortable by Checked in (default, newest first) and Time in interview.
- Clicking a row opens the visit record sheet. Clicking the candidate name goes to that candidate's history.

## 2. Visit record

Right `Sheet`, 480 px.

```text
Priya Shah                                  [Edit]
Senior Frontend Engineer · Finished during an extension

Candidate    priya@mail.com · +91 98...
Interviewer  Arjun Mehta
-- Timeline -------------------------------------
o 10:42  Checked in by Kavya (TA)
o 12:30  Interview started
o 14:30  Reminder 1 sent · Delivered
o 14:38  Checked out by Arjun Mehta (interviewer)
Time in interview  2h 08m     Extensions  o . 1 of 2
```

- A vertical timeline shows everything that happened, in order. Read-only facts are plain text.
- **Edit** turns only four fields into inputs: name, phone, role, interviewer (`InterviewerCombobox`). Everything else stays read-only, with a muted "Can't be edited" caption on hover.
- Footer while editing: **Cancel** / **Save changes**. Toast "Record updated". No change log is shown, because edits are not logged.
- Edit is available only on checked-out visits.

## 3. Candidate history

Route: `/history/candidates/:email`. Reached from the Candidates tab search or by clicking a candidate name.

- Header card: initials avatar, latest name, email, phone, total visits.
- Below it, a vertical list of visit cards, newest first, each with date, role, interviewer, time and `OutcomeBadge`. Clicking one opens the visit record sheet.
- Candidates tab: a search box (name or email) above a simple table of candidates with visit count and last visit date.

## 4. Interviewer history

Route: `/history/interviewers/:id`.

- Header: interviewer name, `AccountStatusBadge`, `DateRangePicker` (default Today).
- Table of candidates they interviewed in the range: candidate, role, interview start, time, outcome. Visits that ended "left before the interview started" are not listed.
- Interviewers tab: table of interviewers with interviews in the selected range; click one to open it.

## 5. My history (interviewer)

Route: `/my-history`. Same layout as Interviewer history, locked to the signed-in interviewer. Below 768 px the table becomes a card list. No email or phone anywhere, and no edit.

## States

| State | Treatment |
|-------|-----------|
| No results for filters | `EmptyState` `SearchX`: "No visits match these filters" + Clear filters |
| No visits ever | `EmptyState` `History`: "No visits yet" / "Visits appear here after checkout." |
| Loading | 10 skeleton rows; filters stay usable |
| Save fails | Inline `Alert` in the sheet; values kept |

## Done when

- [ ] All five filters combine and are kept in the URL.
- [ ] Only the four editable fields can be changed in the sheet.
- [ ] Deactivated interviewers still show on old records, visibly marked.
- [ ] Interviewer views never show email or phone and work at 375 px.
- [ ] No export control exists.
