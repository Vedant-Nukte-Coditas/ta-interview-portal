# Design: Login & Accounts

Builds on [design-system.md](../design-system.md). Spec: [spec.md](./spec.md).

## Screens

1. Sign in
2. Forgot password
3. Set password (invite and reset links)
4. Team (admin: TA member accounts)
5. Session ending and logout

## Auth layout (screens 1 to 3)

No app shell. Split screen at 1024 px and wider, a single centered card below that.

```text
+------------------------------+-------------------------------------+
|                              |                                     |
|   [Logo] TA Interview Portal |       Sign in                       |
|                              |       Email    [               ]    |
|   soft indigo gradient panel |       Password [            ][eye]  |
|   with a simple line         |                  Forgot password?   |
|   illustration of a lobby    |       [        Sign in         ]    |
|                              |                                     |
+------------------------------+-------------------------------------+
```

- Left panel: `bg-gradient-to-br from-indigo-600 to-violet-600`, white logo and one line: "Track every candidate from check-in to checkout." Hidden below 1024 px.
- Right: card `max-w-sm`, heading in Page title style, full-width primary button.

## 1. Sign in

- Email and password fields; the password has a show/hide eye toggle.
- Wrong email or password: inline `Alert` "Email or password is incorrect." It never says which one.
- Locked after 5 tries: `Alert` with `Lock` icon "Too many attempts. Try again at 14:20." The button stays disabled until then.
- Deactivated account: "This account is deactivated. Contact your admin."
- On success, TA members and admins go to Live view; interviewers go to My candidates.

## 2. Forgot password

- One email field + **Send reset link**.
- Always shows the same confirmation, whether the email exists or not: `MailCheck` icon, "If an account exists for that email, a reset link is on its way. It works for 24 hours." + "Back to sign in".

## 3. Set password (invite or reset)

- Heading: "Set your password" (invite) or "Choose a new password" (reset). The account email is shown read-only.
- New password + confirm password.
- A live checklist under the field; each row turns emerald with a `Check` when met:
  - At least 8 characters
  - At least one letter
  - At least one number
- Expired or used link: a card with a broken-link icon, "This link has expired" / "Ask for a new one.", and **Send a new link** (reset) or "Ask your admin or TA team for a new invite" (invite).
- Success: toast "Password set", then go to Sign in.

## 4. Team (admin only)

Route: `/team`. Primary action: **Add TA member**. Same pattern as the Interviewers screen in 001, so both feel identical.

```text
PageHeader: "Team"                                   [+ Add TA member]
Tabs: Active | Deactivated                   [Search name or email   ]
+--------------------------------------------------------------------+
| Name            Email                Role      Status          ... |
| Kavya Iyer      kavya@co.com         TA        Active           :  |
| Sam Patel       sam@co.com           Admin     Active              |
+--------------------------------------------------------------------+
```

- Admins appear with an "Admin" badge and no row menu, since they can't be changed in the portal. Tooltip on the badge: "Admins are set up outside the portal."
- TA row menu: Send password reset link, Resend invite (pending only), Deactivate or Reactivate.
- Add opens a `Sheet` with Name and Email, captioned "They will get an invite email to set a password." If the email is already used by any account: "This email already has an account."
- Deactivate `ConfirmDialog`: "Deactivate Kavya Iyer? They are signed out right away and can't sign in." Confirm: **Deactivate**.

## 5. Session ending and logout

- User menu (top right): name, role badge, **Log out**. Logout is immediate (no confirm) and lands on Sign in with the toast "You're signed out".
- **Idle warning:** after 1h 58m without activity, a `Dialog` says "You'll be signed out in 2:00 for inactivity." with **Stay signed in**. The countdown uses `tabular-nums`.
- **Midnight logout:** at 23:55 office time a non-blocking banner at the top says "Everyone is signed out at midnight." After logout, the sign-in page shows an info `Alert`: "You were signed out at midnight."
- **Deactivated while signed in, or idle timeout:** the sign-in page shows a matching info `Alert` explaining why.
- Signing out never stops timers, and nothing in the UI suggests it does.

## Done when

- [ ] Sign in, forgot password and set password match the auth layout and work at 375 px.
- [ ] Error copy never reveals whether an email exists.
- [ ] The password checklist updates live as the user types.
- [ ] The Team screen matches the Interviewers screen pattern from 001.
- [ ] Idle and midnight warnings appear before logout happens.
