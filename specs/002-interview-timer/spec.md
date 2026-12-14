# Feature Specification: Interview Timer & Extensions

**Input**: requirements.md - 2-hour permitted duration starting at interview start, reminder email and 15-minute extension when the limit is crossed, at most two extensions, automatic checkout after the second extension runs out.

## Clarifications

- Q: What happens when a reminder email fails to send? → A: The extension still applies. The record keeps the attempt time marked as failed, and the live view flags "reminder not delivered" so a TA member can tell the candidate in person.
- Q: What does the reminder email say? → A: The standard draft in FR-011.
- Q: Keep the filled-in rules for outages and simultaneous checkout? → A: Yes.
- Q: Do timers run when no one is signed in? → A: Yes, always (module 006).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start the interview timer (Priority: P1)

When the interview begins, a TA member marks the interview as started. The 2-hour timer starts from that moment.

**Why this priority**: All time tracking, reminders and automatic checkout depend on the start time.

**Independent Test**: Start the interview on a waiting visit with an interviewer; the visit moves to "in interview", the start time is recorded, and the time limit is start + 2 hours.

**Acceptance Scenarios**:

1. **Given** a waiting visit with an interviewer recorded, **When** a TA member starts the interview, **Then** the visit status becomes "in interview", the start time is recorded, and the current limit is start time + 2 hours.
2. **Given** a waiting visit without an interviewer, **When** a TA member tries to start the interview, **Then** it is refused.
3. **Given** a visit already in interview, **When** someone tries to start it again, **Then** it is refused and the original start time is kept.

---

### User Story 2 - Reminder and extension when the limit is crossed (Priority: P1)

If the candidate is still in the interview when the current limit is reached, the portal sends a reminder email to the candidate and extends the limit by 15 minutes. This happens at most twice.

**Why this priority**: This is the core rule the TA team asked for.

**Independent Test**: Leave a started interview running past 2 hours; one reminder email goes to the candidate and the limit moves to start + 2h15m. Past that, a second email and the limit moves to start + 2h30m.

**Acceptance Scenarios**:

1. **Given** a visit in interview with 0 extensions, **When** the time reaches start + 2h, **Then** a reminder email is sent to the candidate's email, extensions used becomes 1, the send time of reminder 1 is recorded, and the limit becomes start + 2h15m.
2. **Given** a visit in interview with 1 extension, **When** the time reaches start + 2h15m, **Then** a reminder email is sent, extensions used becomes 2, the send time of reminder 2 is recorded, and the limit becomes start + 2h30m.
3. **Given** a visit checked out before the limit, **When** the limit time passes, **Then** no email is sent and no extension is applied.
4. **Given** a reminder email that fails to send, **Then** the extension is still applied, the reminder is recorded with its attempt time and status "failed", and the live view flags the visit "reminder not delivered".

---

### User Story 3 - Automatic checkout after the second extension (Priority: P1)

If the candidate is still in the interview when the second extension runs out, the portal checks them out automatically, whether or not the interview is complete.

**Why this priority**: The requirement caps total interview time at 2h30m.

**Independent Test**: Leave a started interview running past start + 2h30m; the visit is checked out by "system" with outcome "checked out automatically after the second extension ran out".

**Acceptance Scenarios**:

1. **Given** a visit in interview with 2 extensions, **When** the time reaches start + 2h30m, **Then** the visit is checked out through module 003 with checkout by "system" and the automatic outcome.
2. **Given** that automatic checkout, **Then** no third reminder email is sent and no third extension is applied.

---

### Edge Cases

- The reminder email cannot be delivered: see User Story 2, scenario 4.
- The portal is unavailable at the moment a limit is reached: when it is back, every missed step for that visit is applied in order using the limit times, not the recovery time, so the visit ends in the same state it would have reached. Reminder emails for steps more than 1 minute late are not sent; each such reminder is recorded as not delivered, so the live view flags it and TA can tell the candidate in person.
- A TA member or the interviewer checks the candidate out at the same moment a limit is reached: whichever is recorded first wins; a checked-out visit receives no further emails or extensions.
- Every user is logged out at midnight while an interview is running: the timer carries on.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A TA member MUST be able to start the interview on a waiting visit that has an interviewer recorded.
- **FR-002**: Starting the interview MUST be refused when no interviewer is recorded.
- **FR-003**: On start the portal MUST record the interview start time and set the status to "in interview".
- **FR-004**: The permitted interview duration MUST be 2 hours from the interview start time.
- **FR-005**: When an in-interview visit reaches its current limit with fewer than 2 extensions used, the portal MUST send a reminder email to the candidate's recorded email and extend the limit by 15 minutes.
- **FR-006**: The portal MUST record the number of extensions used (0, 1 or 2) and, for each reminder email, its send attempt time and whether it was sent or failed.
- **FR-007**: No visit MUST ever receive more than 2 extensions.
- **FR-008**: When an in-interview visit reaches its limit with 2 extensions used, the portal MUST check it out automatically (module 003) with checkout by "system".
- **FR-009**: Checked-out visits MUST NOT receive reminder emails or extensions.
- **FR-010**: Limits, reminder emails and automatic checkout MUST be enforced without any user action, including when no user is signed in (for example after the midnight logout).
- **FR-011**: The reminder email MUST be sent from the TA team's email address with:
  - Subject: `Your interview time has been extended`
  - Body: `Hi <candidate name>, your interview for <role> has gone past the permitted time. We have extended it by 15 minutes. Extension <1 or 2> of 2.`
- **FR-012**: A failed reminder email MUST NOT stop or delay the extension, and MUST be flagged on the visit in the live view (module 004) until the visit is checked out.

### Key Entities

- **Visit** (from 001): gains interview start time, current limit, extensions used, and reminder 1 and reminder 2 (each with attempt time and sent/failed status).
- **Reminder email**: Sent to the candidate's email when a limit is crossed. Has an attempt time and a sent/failed status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Reminder emails go out within 1 minute of the limit being reached.
- **SC-002**: Automatic checkout happens within 1 minute of start + 2h30m.
- **SC-003**: 0 visits with more than 2 extensions.
- **SC-004**: 0 interviews with total time over 2h30m plus the 1-minute tolerance.
- **SC-005**: 100% of failed reminder emails are flagged in the live view.

## Assumptions

- Times are measured on the portal's clock, not a user's device, and shown in the office time zone (module 006).
- "Crossed" means the moment elapsed interview time reaches the current limit.
- The TA team's sending email address is configured when the portal is set up.
