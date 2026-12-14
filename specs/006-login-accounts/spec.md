# Feature Specification: Login & Accounts

**Input**: requirements.md - "Login and logout": who logs in (admins, TA members, interviewers), accounts, sign-in and passwords, logout.

## Clarifications

- Q: Can one person be both a TA member and an interviewer? → A: No. Each email belongs to exactly one account with exactly one role.
- Q: When a user is deactivated while logged in, when do they lose access? → A: Immediately.
- Q: Password rules? → A: At least 8 characters with at least one letter and one number. After 5 wrong passwords in a row, the account cannot sign in for 15 minutes.
- Q: Can an admin deactivate another admin? → A: No. Admin accounts are managed only during portal setup.
- Q: Midnight in which time zone? → A: The office time zone, set during portal setup. All times in the portal are shown in it.
- Q: Do timers keep running when everyone is logged out? → A: Yes. Limits, reminders and automatic checkout never depend on anyone being logged in.
- Q: What do interviewers see? → A: Their own candidates without contact details (modules 004, 005).
- Q: What happens when an interviewer's email is edited? → A: It becomes their login email (module 001).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sign in and out (Priority: P1)

An admin, TA member or interviewer signs in with email and password, uses the portal for their role, and logs out with the logout button.

**Why this priority**: No other module can be used without signing in.

**Independent Test**: Sign in with a valid account; the portal opens for that role. Press logout; the login page shows and portal pages cannot be opened without signing in again.

**Acceptance Scenarios**:

1. **Given** an active account with a password set, **When** the user signs in with the right email and password, **Then** the portal opens with the actions allowed for their role.
2. **Given** a wrong email or password, **When** the user signs in, **Then** sign-in is refused with one message that does not say which of the two was wrong.
3. **Given** 5 wrong passwords in a row for one account, **Then** that account cannot sign in for 15 minutes, even with the right password, and the login page says so.
4. **Given** a deactivated account, **When** the user signs in with the right password, **Then** sign-in is refused.
5. **Given** a signed-in user, **When** they press logout, **Then** their session ends and the login page is shown.
6. **Given** no one is signed in, **When** someone opens any portal page, **Then** the login page is shown instead.

---

### User Story 2 - Automatic logout (Priority: P1)

Users are logged out after 2 hours without activity, and everyone is logged out at midnight.

**Why this priority**: Required by the TA team; protects candidate data on shared front-desk machines.

**Independent Test**: Leave a session idle for 2 hours; the next action shows the login page. Stay active across midnight; at midnight the session ends.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no activity for 2 hours, **Then** they are logged out.
2. **Given** any signed-in user, **When** the office clock reaches midnight, **Then** they are logged out, however recently they were active.
3. **Given** an interview is running when everyone is logged out, **Then** its timer, reminder emails and automatic checkout carry on (module 002).

---

### User Story 3 - Invite and set a password (Priority: P1)

Every new account (TA member or interviewer) gets an invite email with a link to set their own password.

**Why this priority**: The only way a new user can get a password.

**Independent Test**: Create an account; the invite email arrives; the link lets the user set a password and sign in. After 24 hours the link no longer works and a new one can be sent.

**Acceptance Scenarios**:

1. **Given** a new TA member account (story 4) or a new interviewer (module 001), **Then** an invite email with a set-password link is sent to their email.
2. **Given** a valid invite link, **When** the user sets a password that meets the rules, **Then** the password is saved and they can sign in.
3. **Given** a password that is shorter than 8 characters or has no letter or no number, **Then** it is refused with the rules shown.
4. **Given** an invite link older than 24 hours, or already used, **Then** it does not work and the page says the link has expired.
5. **Given** an expired invite, **When** it is sent again (by an admin for a TA member; by a TA member or admin for an interviewer), **Then** a new 24-hour link is sent and every earlier link for that user stops working.

---

### User Story 4 - Admin manages TA member accounts (Priority: P1)

An admin adds TA members, deactivates those who leave and reactivates them if they return.

**Why this priority**: TA members cannot use the portal without an account.

**Independent Test**: Add a TA member; they get an invite. Deactivate them; they are signed out and cannot sign in. Reactivate them; they can sign in again.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they add a TA member with name and email, **Then** an active TA member account is created and an invite is sent.
2. **Given** an email that already belongs to any account (admin, TA member or interviewer), **When** an admin adds a TA member with it, **Then** it is refused.
3. **Given** an active TA member, **When** an admin deactivates them, **Then** any session they have ends at once and they cannot sign in.
4. **Given** a deactivated TA member, **When** an admin reactivates them, **Then** they can sign in again with their existing password.
5. **Given** a TA member, **Then** they cannot open TA member account management.
6. **Given** any user, **Then** there is no way in the portal to create an admin, promote a user to admin, or deactivate an admin.
7. **Given** any account, **Then** there is no way to delete it; past records keep showing who did what.

---

### User Story 5 - Reset a forgotten password (Priority: P2)

A user who forgets their password asks for a reset link from the login page. An admin can also send a reset link to any TA member or interviewer.

**Why this priority**: Needed, but less often than sign-in.

**Independent Test**: Request a reset for an active account; a link arrives, a new password can be set, and the old password stops working.

**Acceptance Scenarios**:

1. **Given** the login page, **When** a user enters their email and asks for a reset, **Then** the page shows the same message whether or not the email has an account, and an active account receives a reset link.
2. **Given** an admin, **When** they send a reset link to a TA member or interviewer, **Then** that user receives a reset link.
3. **Given** a valid reset link, **When** the user sets a new password that meets the rules, **Then** the old password stops working, the lockout count is cleared, and all their sessions end.
4. **Given** a reset link older than 24 hours, or already used, **Then** it does not work; a new one can be requested.
5. **Given** a deactivated account, **Then** no reset link is sent.

---

### Edge Cases

- A user is deactivated while signed in: their session ends at once; their next action shows the login page.
- An interviewer is deactivated on the interviewer list (module 001): their login is blocked the same way; reactivating restores it.
- An interviewer's email is edited (module 001): the new email becomes their login, their password is unchanged, and unused invite or reset links stop working; if they never set a password a new invite goes to the new email.
- A user has the portal open on two devices: both sessions are independent; logout on one does not end the other, but deactivation and password reset end both.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every portal page except login, set-password and reset-password MUST require a signed-in user.
- **FR-002**: Users MUST sign in with email and password.
- **FR-003**: Each email MUST belong to at most one account, and each account MUST have exactly one role: admin, TA member or interviewer.
- **FR-004**: Permissions by role:

  | Action | Admin | TA member | Interviewer |
  |--------|:-----:|:---------:|:-----------:|
  | Check in, record interviewer, start interview, check out (modules 001-003) | Yes | Yes | No |
  | Maintain interviewer list, resend interviewer invites (module 001) | Yes | Yes | No |
  | Full live view, visit/candidate/interviewer history, edit after checkout (modules 004, 005) | Yes | Yes | No |
  | See own current and past candidates, no contact details (modules 004, 005) | No | No | Yes |
  | Mark own interview finished (module 003) | No | No | Yes |
  | Add, deactivate, reactivate TA members; resend their invites | Yes | No | No |
  | Send a reset link to a user | Yes | No | No |

- **FR-005**: Admin accounts MUST be created only during portal setup. The portal MUST NOT allow creating, promoting, deactivating or deleting an admin.
- **FR-006**: An admin MUST be able to add (name and email), deactivate and reactivate TA member accounts.
- **FR-007**: No account MUST ever be deleted.
- **FR-008**: A new TA member or interviewer account MUST receive an invite email with a link to set their password.
- **FR-009**: Passwords MUST have at least 8 characters, including at least one letter and one number.
- **FR-010**: After 5 wrong passwords in a row for an account, sign-in MUST be refused for that account for 15 minutes. A successful sign-in or a password reset clears the count.
- **FR-011**: A user MUST be able to request a reset link from the login page. The response MUST NOT reveal whether the email has an account.
- **FR-012**: An admin MUST be able to send a reset link to any TA member or interviewer.
- **FR-013**: Invite and reset links MUST expire after 24 hours or after one use, and MUST be re-sendable. Sending a new link MUST cancel earlier unused links for that user.
- **FR-014**: A deactivated user MUST NOT be able to sign in, and any open session MUST end immediately.
- **FR-015**: Users MUST be able to log out at any time with a logout button.
- **FR-016**: A user MUST be logged out automatically after 2 hours without activity.
- **FR-017**: Every user MUST be logged out automatically at midnight in the office time zone.
- **FR-018**: All times in the portal MUST be shown in the office time zone.
- **FR-019**: Timers, reminder emails and automatic checkout MUST NOT depend on any user being signed in.
- **FR-020**: Every recorded action (check-in, checkout, and so on) MUST record the signed-in user who did it.

### Key Entities

- **Account**: One user of the portal. Name, email (unique across all accounts), role (admin, TA member, interviewer), active or deactivated, password.
- **Invite / reset link**: Sent by email, valid for 24 hours or one use.
- **Session**: A signed-in period on one device. Ends on logout, 2 hours idle, midnight, deactivation or password reset.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with a password can sign in in under 30 seconds.
- **SC-002**: Invite and reset emails arrive within 2 minutes.
- **SC-003**: 0 portal pages (other than login and password pages) open without signing in.
- **SC-004**: A deactivated user loses access within 5 seconds.
- **SC-005**: 100% of sessions end by midnight in the office time zone.

## Assumptions

- The office time zone and the admin accounts are set during portal setup.
- An interviewer's "current candidates" are their visits that are waiting or in interview.
