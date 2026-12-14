# Feature Specification: Visit Check-in

**Input**: requirements.md - "When a candidate arrives, TA checks them in on the portal", plus the visit fields recorded at check-in and the interviewer rules.

## Clarifications

- Q: Can a candidate with an open visit be checked in again? → A: No. Refused until the open visit is checked out.
- Q: Can the interviewer change after the interview starts? → A: No. It can change only while the candidate is waiting.
- Q: How is the interviewer recorded? → A: Picked from an interviewer list kept in the portal.
- Q: What can TA members do to the interviewer list? → A: Add, edit, deactivate. Deactivated interviewers cannot be picked for new visits but stay in history. No one is ever deleted.
- Q: How is a returning candidate recognised? → A: By email. Check-in pre-fills name and phone from the candidate's last visit.
- Q: What happens when an interviewer is added, deactivated or has their email edited? → A: Adding creates their login account and sends an invite; deactivating blocks their login at once; reactivating restores it; an edited email becomes their login email. An email already used by any account cannot be used for an interviewer.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Check in an arriving candidate (Priority: P1)

A candidate arrives for an interview. A TA member enters the candidate's email, name and phone number and the role they are interviewing for, and checks them in. The portal records the check-in time and which TA member did it. The candidate is now waiting.

**Why this priority**: Every other module starts from a checked-in visit. Without check-in there is nothing to time, check out, show or look back on.

**Independent Test**: Check in a candidate with all fields filled; the visit exists with status "waiting", the check-in time, and the TA member who checked them in.

**Acceptance Scenarios**:

1. **Given** a TA member is using the portal, **When** they enter email, name, phone and role and check the candidate in, **Then** a new visit is created with status "waiting", the current time as check-in time, and that TA member as the check-in TA.
2. **Given** the check-in form, **When** any of email, name, phone or role is missing, **Then** check-in is refused and the missing fields are shown.
3. **Given** the check-in form, **When** the email is not a valid email address, **Then** check-in is refused with a message that the email is invalid (the email is needed for reminder emails).
4. **Given** an email that belongs to a candidate seen before, **When** the TA member enters it, **Then** name and phone are pre-filled from that candidate's last visit and can be changed before check-in.
5. **Given** a candidate whose email already has an open visit, **When** a TA member tries to check them in, **Then** check-in is refused with a message that the candidate is already on site.

---

### User Story 2 - Record the interviewer (Priority: P1)

Before the interview can start, a TA member picks the one interviewer who will take the interview from the interviewer list.

**Why this priority**: The interview timer cannot start until an interviewer is recorded, and interviewer history depends on it.

**Independent Test**: Pick an interviewer on a waiting visit; the visit shows that interviewer. Pick another; it replaces the first.

**Acceptance Scenarios**:

1. **Given** a waiting visit with no interviewer, **When** a TA member picks an active interviewer from the list, **Then** the visit holds exactly that one interviewer.
2. **Given** a waiting visit, **When** someone tries to start the interview without an interviewer recorded, **Then** the start is refused with a message that an interviewer must be recorded first.
3. **Given** a waiting visit that already has an interviewer, **When** a TA member picks a different interviewer, **Then** the new interviewer replaces the old one, and the visit still has exactly one.
4. **Given** a visit in interview, **When** a TA member tries to change the interviewer, **Then** it is refused.

---

### User Story 3 - Maintain the interviewer list (Priority: P1)

TA members keep the list of interviewers that can be picked: they add new interviewers, correct their details, and deactivate those who no longer interview.

**Why this priority**: The interviewer cannot be recorded without at least one interviewer on the list.

**Independent Test**: Add an interviewer; they can be picked. Deactivate them; they can no longer be picked, and past visits still show them.

**Acceptance Scenarios**:

1. **Given** the interviewer list, **When** a TA member adds an interviewer with name and email, **Then** the interviewer is active, can be picked on waiting visits, has an interviewer login account, and is sent an invite email (module 006).
2. **Given** an interviewer, **When** a TA member edits their name or email, **Then** the change shows everywhere that interviewer appears, history included, and an edited email becomes their login email (module 006).
3. **Given** an active interviewer, **When** a TA member deactivates them, **Then** they cannot be picked for new visits, every visit that already records them keeps them, and their login is blocked at once.
4. **Given** a deactivated interviewer, **When** a TA member reactivates them, **Then** they can be picked again and can sign in again.
5. **Given** the interviewer list, **Then** there is no way to delete an interviewer.
6. **Given** an email already used by any account (admin, TA member or interviewer), **When** a TA member adds an interviewer with it, **Then** it is refused.
7. **Given** an interviewer whose invite expired, **When** a TA member resends it, **Then** a new invite goes out (module 006).

---

### Edge Cases

- A candidate comes back for another round after their earlier visit was checked out: a new, separate visit is created and linked to the same candidate by email; earlier visits are untouched.
- A candidate with an open visit is checked in again: refused (see User Story 1, scenario 5).
- An interviewer is deactivated while assigned to a waiting visit: the visit keeps them and the interview can still start.
- Adding an interviewer with an email already used by any account: refused with a message that the email is already in use.
- A waiting candidate leaves without being interviewed: checked out through module 003 with outcome "left before the interview started".

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The portal MUST let a TA member check in a candidate by entering email, name, phone number and role.
- **FR-002**: Email, name, phone number and role MUST all be required at check-in.
- **FR-003**: The email MUST be a valid email address.
- **FR-004**: On check-in the portal MUST record the check-in time and the TA member who checked the candidate in.
- **FR-005**: A newly checked-in visit MUST have status "waiting" (checked in, interview not started).
- **FR-006**: Check-in MUST NOT start the interview timer.
- **FR-007**: A TA member MUST be able to pick exactly one active interviewer from the interviewer list for a waiting visit.
- **FR-008**: A visit MUST never hold more than one interviewer.
- **FR-009**: Replacing the interviewer on a waiting visit MUST be allowed; it replaces, never adds.
- **FR-010**: The interviewer MUST NOT be changeable once the interview has started, except through a post-checkout edit (module 005).
- **FR-011**: TA members MUST be able to add interviewers (name and email, both required, email not used by any other account), edit them, deactivate them and reactivate them. Interviewers MUST NOT be deletable.
- **FR-011a**: Adding an interviewer MUST create their interviewer login account and send an invite; deactivating MUST block their login immediately; reactivating MUST restore it; editing their email MUST change their login email (module 006).
- **FR-012**: Only active interviewers MUST be pickable for a visit.
- **FR-013**: A candidate MUST be identified by email. Each check-in MUST create a new visit linked to the candidate with that email, creating the candidate if the email is new.
- **FR-014**: When the email belongs to a known candidate, check-in MUST pre-fill name and phone from that candidate's last visit; the TA member can change them.
- **FR-015**: Name and phone MUST be stored on each visit as entered at check-in, so a later visit does not change what an earlier visit shows.
- **FR-016**: Check-in MUST be refused when the candidate's email already has a visit that is not checked out.

### Key Entities

- **Candidate**: The person being interviewed, identified by email. One candidate can have many visits.
- **Visit**: One trip to the office for one interview. Holds candidate (by email), name and phone as entered, role, check-in time, check-in TA member, interviewer, status, and the fields filled in by modules 002 and 003.
- **TA member**: A signed-in TA member or admin (module 006). Recorded as who checked a candidate in.
- **Interviewer**: The person taking the interview. Name, email (unique across all accounts), active or deactivated. Has an interviewer login account (module 006). Exactly one per visit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A TA member can check in a candidate in under 1 minute.
- **SC-002**: 100% of visits have email, name, phone, role, check-in time and check-in TA member recorded.
- **SC-003**: 0 interviews start without an interviewer recorded.
- **SC-004**: 0 visits hold more than one interviewer.
- **SC-005**: 0 candidates have more than one open visit at the same time.

## Assumptions

- Every action in this module is done by a signed-in TA member or admin (module 006). Interviewers cannot use it. Candidates never sign in.
