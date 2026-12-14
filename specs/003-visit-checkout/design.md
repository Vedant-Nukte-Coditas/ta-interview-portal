# Design: Visit Checkout & Outcome

Builds on [design-system.md](../design-system.md). Spec: [spec.md](./spec.md).

This module owns the checkout actions and the outcome display. It has no page of its own; actions live on live view cards (004) and in the visit sheet.

## 1. Check out (TA member, admin)

- On every live view card menu and in the visit sheet footer: outline button, `LogOut` icon, **Check out**.
- Always goes through `ConfirmDialog`. The dialog shows the outcome the portal will record, so TA knows what happens before confirming:

| Visit state | Dialog text | Outcome preview |
|-------------|-------------|-----------------|
| Waiting | "Check out Priya Shah? The interview hasn't started." | `OutcomeBadge` Left before the interview started |
| In interview, main 2 hours | "Check out Priya Shah? Interview time so far: 1h 12m." | Finished within 2 hours |
| In an extension | "Check out Priya Shah? Interview time so far: 2h 08m." | Finished during an extension |

- Confirm button: **Check out**. TA cannot pick the outcome; it is shown read-only.
- Success: the card fades out of live view; toast "Priya Shah checked out · Finished within 2 hours" with a "View record" link.
- Already checked out (race, for example automatic checkout happened first): the dialog closes and an info toast says "Priya Shah was already checked out" with the actual outcome.

## 2. Mark interview finished (interviewer)

- On the interviewer's "My candidates" card: primary button **Mark interview finished**, full width on mobile (44 px tall).
- `ConfirmDialog`: "Mark your interview with Priya Shah as finished? This checks the candidate out." Confirm: **Mark finished**.
- Success: the card moves to a "Finished today" list on the same screen; toast "Interview marked finished".
- Interviewers never see the candidate's email or phone in this flow.

## 3. Outcome display

Uses the shared `OutcomeBadge` everywhere (sheet, history tables, toasts).

| Outcome | Badge |
|---------|-------|
| Finished within 2 hours | emerald, `CheckCircle2` |
| Finished during an extension | amber, `CheckCircle2` |
| Checked out automatically | red, `TimerOff` |
| Left before the interview started | slate, `LogOut` |

"Checked out by" shows the TA member's name, the interviewer's name with the caption "(interviewer)", or a `Bot` icon with "System" for automatic checkout.

## Done when

- [ ] Every checkout goes through the confirm dialog with the outcome preview.
- [ ] The interviewer flow works at 375 px and never shows contact details.
- [ ] Outcome badges match the table everywhere they appear.
