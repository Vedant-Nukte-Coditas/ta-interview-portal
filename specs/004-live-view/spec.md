# Feature Specification: Live View

**Input**: requirements.md - "Live view: everyone currently on site, split into waiting (checked in, interview not started) and in interview, with time remaining and extensions used".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See who is on site right now (Priority: P1)

A TA member opens the live view and sees every candidate who is checked in and not yet checked out, split into two groups: waiting, and in interview.

**Why this priority**: This is how the TA team knows who is in the building and who needs attention.

**Independent Test**: Check in two candidates and start one interview; the live view shows one under "waiting" and one under "in interview". Check one out; they disappear.

**Acceptance Scenarios**:

1. **Given** open visits, **When** a TA member opens the live view, **Then** each open visit appears in exactly one group: "waiting" or "in interview".
2. **Given** a waiting candidate, **When** their interview starts, **Then** they move from "waiting" to "in interview" without the TA member reloading.
3. **Given** a candidate in interview, **When** they are checked out (by a TA member or the system), **Then** they leave the live view without reloading.

---

### User Story 2 - See time remaining and extensions used (Priority: P1)

For each candidate in interview, the live view shows the time remaining until the current limit and how many extensions have been used.

**Why this priority**: It lets the TA team act before the limit is crossed.

**Independent Test**: Start an interview; time remaining shows about 2:00:00 and counts down. After the first extension, extensions used shows 1 and time remaining resets to the new limit.

**Acceptance Scenarios**:

1. **Given** a candidate in interview, **Then** the live view shows candidate name, role, interviewer, interview start time, time remaining (current limit minus now) and extensions used (0, 1 or 2).
4. **Given** a reminder email for a candidate in interview failed to send, **Then** the entry shows "reminder not delivered" until the visit is checked out.
2. **Given** an extension is applied, **Then** extensions used and time remaining update without reloading.
3. **Given** a waiting candidate, **Then** the live view shows candidate name, role, interviewer (or that none is recorded yet) and check-in time.

---

### User Story 3 - Interviewer sees their own current candidates (Priority: P2)

A signed-in interviewer sees only the candidates assigned to them who are waiting or in interview, without contact details, and can mark an in-interview one finished (module 003).

**Why this priority**: Lets interviewers track their own interviews; TA keeps the full live view.

**Independent Test**: Assign two visits to interviewer A and one to B; signed in as A, only A's two visits show, with no email or phone.

**Acceptance Scenarios**:

1. **Given** a signed-in interviewer, **Then** they see only visits that record them as interviewer and are waiting or in interview.
2. **Given** each entry, **Then** it shows candidate name, role, status, check-in time, interview start time, time remaining and extensions used, and never the candidate's email or phone.
3. **Given** an in-interview entry, **When** the interviewer marks it finished, **Then** the candidate is checked out (module 003) and the entry leaves the view.
4. **Given** a signed-in interviewer, **Then** they cannot open the full live view.

---

### Edge Cases

- No one on site: both groups are shown as empty.
- Several TA members have the live view open at once: all of them see the same state.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The live view MUST list every visit that is checked in and not checked out, and no other visits.
- **FR-002**: Visits MUST be split into "waiting" (interview not started) and "in interview".
- **FR-003**: Each in-interview entry MUST show time remaining until the current limit and extensions used.
- **FR-004**: Each entry MUST show candidate name, role, interviewer and the relevant time (check-in time for waiting, start time for in interview).
- **FR-005**: The live view MUST update by itself when visits are checked in, started, extended or checked out.
- **FR-006**: Time remaining MUST count down at least once per minute.
- **FR-007**: From the live view a TA member MUST be able to reach the actions for each visit: for waiting visits, record interviewer, start interview and check out; for in-interview visits, check out (modules 001-003).
- **FR-008**: In-interview entries with a failed reminder email MUST show "reminder not delivered" (module 002).
- **FR-009**: The full live view MUST be available to TA members and admins only (module 006).
- **FR-010**: A signed-in interviewer MUST see only their own waiting and in-interview visits, with candidate name, role, status, check-in time, start time, time remaining and extensions used, and MUST NOT see candidate email or phone.
- **FR-011**: The interviewer's view MUST update by itself the same way as the live view (FR-005).

### Key Entities

- Reads **Visit** (modules 001-003). Stores nothing of its own.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Changes to any visit appear in the live view within 5 seconds.
- **SC-002**: Time remaining shown is never more than 1 minute off the true value.
- **SC-003**: A TA member can find a given on-site candidate in under 10 seconds.
