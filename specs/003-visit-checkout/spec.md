# Feature Specification: Visit Checkout & Outcome

**Input**: requirements.md - checkout when the candidate finishes, automatic checkout after the second extension, and the checkout fields and outcome recorded on each visit.

## Clarifications

- Q: Can a waiting candidate who leaves before the interview be checked out? → A: Yes, with a 4th outcome, "left before the interview started". Interview start time and total interview time stay empty.
- Q: Does the TA member choose the outcome? → A: No. The portal sets it.
- Q: Who else can check a candidate out? → A: The visit's interviewer, by marking their own interview finished. The outcome follows the same rules as a TA checkout.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - TA checks out a finished candidate (Priority: P1)

When the interview is over, a TA member checks the candidate out. The portal records the checkout time, the TA member, the outcome and the total interview time, and closes the visit.

**Why this priority**: Closing a visit with its outcome is what makes history meaningful.

**Independent Test**: Check out an in-interview visit before 2 hours; it closes with outcome "finished within the 2 hours", the TA member, checkout time and total time.

**Acceptance Scenarios**:

1. **Given** a visit in interview, **When** a TA member checks the candidate out at or before 2 hours after the interview started, **Then** the visit closes with outcome "finished within the 2 hours".
2. **Given** a visit in interview, **When** a TA member checks the candidate out more than 2 hours after the interview started, **Then** the visit closes with outcome "finished during an extension".
3. **Given** any checkout of an in-interview visit, **Then** checkout time, the TA member who checked out, and total interview time (checkout time minus interview start time) are recorded.
4. **Given** a checked-out visit, **When** someone tries to check it out again, **Then** it is refused.

---

### User Story 2 - System checks out after the second extension (Priority: P1)

Module 002 triggers automatic checkout when the second extension runs out. The visit closes the same way, with "system" as who checked out.

**Why this priority**: Required by the time-limit rule; history must show these visits clearly.

**Independent Test**: Trigger automatic checkout; the visit closes with checkout by "system", outcome "checked out automatically after the second extension ran out", and total time 2h30m.

**Acceptance Scenarios**:

1. **Given** a visit in interview with 2 extensions that reaches its limit, **When** automatic checkout runs, **Then** the visit closes with checkout by "system", checkout time = start + 2h30m, outcome "checked out automatically after the second extension ran out", and total time 2h30m.

---

### User Story 2a - Interviewer marks their interview finished (Priority: P1)

The interviewer, signed in, marks their own interview as finished. This checks the candidate out.

**Why this priority**: The interviewer knows first when the interview ends; this keeps checkout times accurate.

**Independent Test**: Sign in as the visit's interviewer and mark the interview finished; the visit closes with the interviewer as who checked out.

**Acceptance Scenarios**:

1. **Given** a visit in interview, **When** its interviewer marks it finished, **Then** the visit closes with checkout time, checked out by that interviewer, total interview time, and outcome "finished within the 2 hours" (checked out at or before 2 hours after the start) or "finished during an extension" (later).
2. **Given** a visit with a different interviewer, **Then** an interviewer cannot mark it finished.
3. **Given** a waiting visit, **Then** its interviewer cannot mark it finished (only a TA member can check out a waiting candidate).
4. **Given** a visit already checked out, **When** the interviewer marks it finished, **Then** it is refused and the visit is unchanged.

---

### User Story 3 - TA checks out a candidate who left before the interview (Priority: P2)

A waiting candidate leaves before their interview starts. A TA member checks them out so they no longer show as on site.

**Why this priority**: Keeps the live view accurate; less common than normal checkout.

**Independent Test**: Check out a waiting visit; it closes with outcome "left before the interview started" and no interview start or total time.

**Acceptance Scenarios**:

1. **Given** a waiting visit, **When** a TA member checks the candidate out, **Then** the visit closes with checkout time, the TA member, outcome "left before the interview started", and empty interview start time and total interview time.

---

### Edge Cases

- Automatic checkout delayed by an outage: checkout time is the limit time (start + 2h30m), not the time the portal recovered.
- A TA checkout, an interviewer marking finished, and a limit happen at the same moment: whichever is recorded first wins; the others are refused or skipped.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A TA member or admin MUST be able to check out a candidate whose visit is waiting or in interview.
- **FR-001a**: The visit's interviewer MUST be able to mark their own in-interview visit finished, which checks the candidate out. They MUST NOT be able to do this for other interviewers' visits or for waiting visits.
- **FR-002**: On checkout the portal MUST record checkout time and who checked out: the TA member or admin, the interviewer, or "system" for automatic checkout.
- **FR-003**: The portal MUST set the outcome automatically from the state at checkout; no user chooses it:
  - TA checkout of a waiting visit: "left before the interview started"
  - TA or interviewer checkout of an in-interview visit at or before 2 hours after the interview started: "finished within the 2 hours"
  - TA or interviewer checkout of an in-interview visit more than 2 hours after the interview started: "finished during an extension"
  - The outcome is decided by elapsed time, not by the number of extensions recorded, because an extension is applied up to a few seconds after the limit is reached
  - System checkout: "checked out automatically after the second extension ran out"
- **FR-004**: For visits that reached interview, the portal MUST record total interview time as checkout time minus interview start time. For "left before the interview started" it MUST stay empty.
- **FR-005**: A checked-out visit MUST NOT be checked out again and MUST leave the live view (module 004).
- **FR-006**: Automatic checkout MUST use the limit time as checkout time.

### Key Entities

- **Visit** (from 001/002): gains checkout time, checked out by (TA member or admin, interviewer, or "system"), outcome, total interview time, status "checked out".
- **Outcome**: One of four values: finished within the 2 hours; finished during an extension; checked out automatically after the second extension ran out; left before the interview started.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A TA member can check out a candidate in under 15 seconds.
- **SC-002**: 100% of closed visits have checkout time, checked out by and outcome; 100% of closed visits that reached interview also have total interview time.
- **SC-003**: 100% of outcomes match the rules in FR-003.
