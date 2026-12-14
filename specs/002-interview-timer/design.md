# Design: Interview Timer & Extensions

Builds on [design-system.md](../design-system.md). Spec: [spec.md](./spec.md).

This module owns no page of its own. It owns the **Start interview** action and the timer visuals that appear in Live view (004) and the visit sheet.

## 1. Start interview

- Button on a waiting visit card and in the visit sheet: indigo secondary button, `Play` icon, label **Start interview**.
- Disabled with tooltip "Assign an interviewer first" while no interviewer is set.
- Click opens a small `ConfirmDialog`: "Start the interview for Priya Shah with Arjun Mehta? The 2-hour timer starts now and the interviewer can't be changed after this." Confirm: **Start interview**.
- On success the card moves from Waiting to In interview (animated) and the timer starts at `2h 00m`. Toast: "Interview started".

## 2. Timer visuals

All timers use the shared `CountdownTimer`, `ExtensionDots` and `StatusBadge`.

| Phase | Timer text | Color | Badge | Extra |
|-------|-----------|-------|-------|-------|
| Main 2 hours, 10+ min left | `1h 42m` | foreground | In interview (indigo) | thin indigo progress bar |
| Main 2 hours, under 10 min | `09:58` | amber-800 | Under 10 min (amber) | bar turns amber |
| Extension 1 | `14:21` | amber-700 | In extension (amber) | `ExtensionDots` 1 of 2, caption "Extension 1 of 2" |
| Extension 2 | `06:03` | amber-800, red-700 under 5 min | In extension (amber) | `ExtensionDots` 2 of 2, caption "Last extension. Auto checkout at 16:47" |
| Time ran out | card leaves live view | - | - | toast "Priya Shah was checked out automatically" |

Progress bar: 4 px tall under the timer, rounded, fills from the left as time is used. It resets for each extension and then shows the 15-minute window.

Large timer (visit sheet): `Display` style, `tabular-nums`, with "Started 12:30 · Ends 14:30" caption under it.

## 3. Reminder email status

Shown in the visit sheet under "Reminders" as a small timeline:

```text
o  14:30  Reminder 1 sent          Delivered
o  14:45  Reminder 2 sent          Not delivered  [MailWarning]
```

- Delivered: emerald caption. Failed: `ReminderFlag` (red pill) with tooltip "Tell the candidate in person".
- On the live view card the `ReminderFlag` sits in the top-right corner so it's visible without opening anything.
- When a reminder fails, signed-in TA members also get a toast: "Reminder to Priya Shah was not delivered. Tell them in person." It stays until dismissed.

## 4. Announcements (screen readers)

A polite live region announces "10 minutes left for Priya Shah", "Priya Shah: extension 1 of 2 started" and "Priya Shah was checked out automatically". Nothing is announced every second.

## Done when

- [ ] Start interview disabled state, confirm and card move behave as above.
- [ ] Each timer phase matches the table, including color switches at 10 and 5 minutes.
- [ ] A failed reminder is visible on the card, in the sheet and as a sticky toast.
