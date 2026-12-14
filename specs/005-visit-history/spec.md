# Feature Specification: Visit History & Records

**Input**: requirements.md - visit history, candidate history and interviewer history views; records kept forever; TA can edit a record after checkout without the edit being logged; no export.

## Clarifications

- Q: Which fields can be edited after checkout? → A: Candidate name and phone, role, and interviewer. Email, times, extensions, reminders, outcome, total time and who checked in or out stay as recorded.
- Q: How is a returning candidate recognised? → A: By email (module 001).
- Q: Keep the filled-in rules (date filter on check-in date, candidate history newest first)? → A: Yes.
- Q: What can interviewers see of past visits? → A: Only their own, without candidate email or phone.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Browse and filter visit history (Priority: P1)

A TA member looks back at past visits and narrows them down by date range, candidate, interviewer, role and how the visit ended.

**Why this priority**: This is the main reason visits are recorded.

**Independent Test**: With several closed visits, filter by a date range and outcome; only matching visits are listed.

**Acceptance Scenarios**:

1. **Given** closed visits, **When** a TA member opens visit history, **Then** past visits are listed with candidate, role, interviewer, check-in time, checkout time, outcome and total interview time.
2. **Given** visit history, **When** filters for date range, candidate, interviewer, role and/or outcome are applied, **Then** only visits matching all applied filters are listed.
3. **Given** a visit in the list, **When** a TA member opens it, **Then** every recorded field is shown, including check-in and checkout TA members, extensions used and reminder send times.

---

### User Story 2 - Candidate history (Priority: P2)

A TA member opens one candidate and sees all their visits, for candidates who come back for more rounds.

**Why this priority**: Supports multi-round hiring but is not needed for day one.

**Independent Test**: Check in the same candidate on two days; their candidate history lists both visits.

**Acceptance Scenarios**:

1. **Given** a candidate with several visits, **When** a TA member opens their candidate history, **Then** all of that candidate's visits are listed, newest first.

---

### User Story 3 - Interviewer history (Priority: P2)

A TA member picks an interviewer and a day or date range, and sees which candidates that interviewer took.

**Why this priority**: Useful for reporting; depends on consistent interviewer identity from module 001.

**Independent Test**: Pick an interviewer and a date; only the visits that interviewer took on that date are listed.

**Acceptance Scenarios**:

1. **Given** visits taken by an interviewer, **When** a TA member selects the interviewer and a day or date range, **Then** the candidates and visits that interviewer took in that range are listed.

---

### User Story 3a - Interviewer sees their own past candidates (Priority: P2)

A signed-in interviewer looks back at the candidates they interviewed.

**Why this priority**: Required by the login section; smaller than the TA history views.

**Independent Test**: Signed in as an interviewer, the past list shows only their own checked-out visits in which they took the interview, with no email or phone.

**Acceptance Scenarios**:

1. **Given** a signed-in interviewer, **Then** they see only checked-out visits that record them as interviewer, newest first, filterable by date range (check-in date).
2. **Given** each entry, **Then** it shows candidate name, role, check-in, start and checkout times, extensions used, outcome and total interview time, and never the candidate's email or phone.
3. **Given** a signed-in interviewer, **Then** they cannot open visit history, candidate history or interviewer history for anyone, and cannot edit any visit.

---

### User Story 4 - Edit a closed visit (Priority: P3)

After checkout, a TA member corrects a visit record, for example a misspelled name.

**Why this priority**: Corrections are rare.

**Independent Test**: Edit a field on a checked-out visit; the change is saved and shown everywhere.

**Acceptance Scenarios**:

1. **Given** a checked-out visit, **When** a TA member edits candidate name, phone, role or interviewer and saves, **Then** the changed values are stored on that visit only and shown in all history views.
2. **Given** a checked-out visit, **Then** email, check-in time, interview start time, checkout time, extensions, reminders, outcome, total interview time and who checked in or out cannot be edited.
3. **Given** a visit that is not checked out, **Then** it cannot be edited through this feature.
4. **Given** an edit, **Then** no record is kept of who edited, when, or the old values.
5. **Given** an edit to the interviewer, **Then** the new interviewer is picked from the interviewer list (active interviewers only), and the visit still has exactly one.

---

### Edge Cases

- Filters match nothing: an empty result is shown with a clear "no visits found" message.
- A visit with outcome "left before the interview started" has no interviewer-taken interview; it is listed in visit and candidate history but not in interviewer history or in the interviewer's own past list.
- A deactivated interviewer still appears in history and can still be chosen as a history filter.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The portal MUST show visit history filterable by date range, candidate, interviewer, role and outcome, alone or combined.
- **FR-002**: The portal MUST show all visits of one candidate (candidate history).
- **FR-003**: The portal MUST show which candidates an interviewer took on a given day or date range (interviewer history).
- **FR-004**: Visit records MUST be kept forever. There MUST be no way to delete a visit record.
- **FR-005**: A TA member MUST be able to edit candidate name, phone, role and interviewer on a visit after checkout. No other field MUST be editable.
- **FR-006**: Edits MUST NOT be logged.
- **FR-007**: History MUST be viewable in the portal only. There MUST be no export (no download, file or print-to-file feature).
- **FR-008**: The date range filter MUST match on check-in date.
- **FR-009**: The outcome filter MUST offer all four outcomes from module 003.
- **FR-010**: Candidate history MUST list all visits with the candidate's email, newest first.
- **FR-011**: Visit, candidate and interviewer history and post-checkout editing MUST be available to TA members and admins only (module 006).
- **FR-012**: A signed-in interviewer MUST see only their own checked-out visits in which they took the interview (visits that ended "left before the interview started" are not included), newest first, filterable by date range, without candidate email or phone, and MUST NOT edit them.
- **FR-013**: "Checked out by" MUST show the TA member or admin, the interviewer, or "system" (module 003).

### Key Entities

- Reads **Visit**, **Candidate** and **Interviewer** (modules 001-003). Edits **Visit** after checkout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A TA member can find a specific past visit in under 30 seconds.
- **SC-002**: Filtered results show in under 3 seconds with several years of records.
- **SC-003**: 100% of visits ever created remain in history.
