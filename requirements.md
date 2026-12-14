# TA Interview Portal - Original Requirement

Source: initial request from the TA team.

The TA team wants to track candidates coming in and going out for interviews.

- When a candidate arrives, TA checks them in on the portal.
- The permitted interview duration is 2 hours.
- The timer starts when the candidate's interview starts (not at check-in).
- If the candidate finishes within 2 hours, they are checked out.
- If the time limit is crossed, send a reminder email to the candidate and extend the time by 15 minutes.
- The extension can happen at most twice.
- After the second extension runs out, the candidate is checked out regardless of whether the interview is complete.
- If a candidate leaves before their interview starts, TA checks them out.

### Reminder email

- Sent from the TA team's email address.
- Subject: "Your interview time has been extended"
- Body: "Hi <candidate name>, your interview for <role> has gone past the permitted time. We have extended it by 15 minutes. Extension <1 or 2> of 2."
- If the email fails to send, the 15-minute extension still applies. The visit is flagged "reminder not delivered" in the live view so TA can tell the candidate in person.

## Login and logout

### Who logs in

- **Admins:** can do everything a TA member can, and also manage TA member accounts. There can be several admins.
- **TA members:** run the portal (check-in, interview start, checkout, interviewer list, history).
- **Interviewers:** see their own current and past candidates, and can mark their own interview as finished, which checks the candidate out. Interviewers never see a candidate's email or phone number.
- Candidates never log in.
- Each email belongs to one account with one role. The same person cannot be both a TA member and an interviewer.

### Accounts

- Admins are created only during portal setup. They cannot be created, promoted or deactivated inside the portal.
- An admin adds, deactivates and reactivates TA member accounts.
- Adding an interviewer to the interviewer list creates their account and sends them an invite email. Deactivating an interviewer blocks their login; reactivating restores it.
- Changing an interviewer's email on the interviewer list changes their login email. Their password stays the same.
- A deactivated user cannot log in. If they are logged in when deactivated, they are logged out immediately.

### Sign-in and passwords

- Users sign in with email and password.
- A password must be at least 8 characters and contain at least one letter and one number.
- After 5 wrong passwords in a row, the account cannot sign in for 15 minutes.
- A new account gets an invite email with a link to set their own password.
- A user who forgets their password can request a reset link by email from the login page. An admin can also send a user a reset link.
- Invite and reset links expire after 24 hours and can be sent again.

### Logout

- A user can log out at any time with a logout button.
- A user is logged out automatically after 2 hours without activity.
- Everyone is logged out automatically at midnight in the office time zone. The office time zone is set during portal setup, and all times in the portal are shown in it.
- Interview timers, reminder emails and automatic checkout keep running when no one is logged in.

## Side requirement: visit and interviewer records

Every candidate visit is recorded and kept, so the TA team can look back at who came in, who interviewed them, and how the visit ended.

### What is recorded for each visit

- Candidate details: name, email (needed for the reminder email), phone number
- Role or position the candidate is interviewing for
- Check-in time, and which TA member checked the candidate in
- The interviewer who took the interview (exactly one per interview)
- Interview start time
- Extensions used (0, 1 or 2), and when each reminder email was sent and whether it was delivered or failed
- Checkout time, and who checked the candidate out: a TA member, the interviewer (by marking the interview finished), or "system" for an automatic checkout
- How the visit ended:
  - finished within the 2 hours
  - finished during an extension
  - checked out automatically after the second extension ran out
  - left before the interview started
- Total time spent in the interview (left empty when the candidate left before the interview started)

### Interviewer list

- TA keeps a list of interviewers in the portal, each with a name and an email. Two interviewers cannot share an email.
- TA can add, edit, deactivate and reactivate interviewers. Interviewers are never deleted.
- The interviewer for a visit is picked from this list. Only active interviewers can be picked.
- A deactivated interviewer stays on every visit that already records them, and stays in history.

### What the TA team can see

- **Live view:** everyone currently on site, split into waiting (checked in, interview not started) and in interview, with time remaining, extensions used, and a "reminder not delivered" flag when a reminder email failed
- **Visit history:** past visits, filterable by date range (by check-in date), candidate, interviewer, role and how the visit ended
- **Candidate history:** all visits of one candidate, newest first, for candidates who come back for more rounds
- **Interviewer history:** which candidates an interviewer took on a given day or date range (visits that ended "left before the interview started" are not included)

### Rules

- Visit records are kept forever; they are never removed from history.
- Each interview has exactly one interviewer.
- The interviewer must be recorded before the interview timer can start.
- The interviewer can be changed while the candidate is waiting. Once the interview starts it is locked.
- A candidate is identified by email. A returning candidate's name and phone are pre-filled from their last visit and can be changed at check-in.
- Name and phone are kept on each visit as entered, so changing them on one visit does not change any other visit.
- A candidate can have only one open visit at a time. Checking in a candidate who is already on site is refused.
- How the visit ended is set by the portal, not chosen by TA.
- A TA member can edit a visit record after checkout: candidate name, phone, role and interviewer only. Email, times, extensions, reminders, outcome, total time and who checked in or out cannot be edited. Edits are not logged.
- History is viewed in the portal only; there is no export.
