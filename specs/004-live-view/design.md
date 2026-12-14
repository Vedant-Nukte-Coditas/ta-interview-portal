# Design: Live View

Builds on [design-system.md](../design-system.md). Spec: [spec.md](./spec.md).

The home screen for TA members and admins, and in a reduced form for interviewers. People will leave it open all day, so it must read well from a distance and stay calm until something needs attention.

## 1. Live view (TA member, admin)

Route: `/` (default after sign-in). Primary action: **Check in** (links to 001).

```text
PageHeader: "Live view"   "Updated 14:05"                    [+ Check in]

+-------------+ +-------------+ +-------------+ +----------------------+
| On site     | | Waiting     | | In interview| | Needs attention      |
| 6           | | 2           | | 4           | | 1  (reminder failed) |
+-------------+ +-------------+ +-------------+ +----------------------+

Waiting (2)                          In interview (4)
+-------------------------------+    +---------------------------------+
| (PS) Priya Shah        Waiting|    | (RK) Rahul Kumar  [! Reminder]  |
| Senior Frontend Eng.          |    | Backend Engineer                |
| Checked in 10:42 · 23m ago    |    | Arjun Mehta                     |
| Interviewer: Arjun Mehta  [v] |    |   09:58        o o  1 of 2      |
|                               |    | [=========-----]                |
| [Start interview]   [:]       |    | Ends 14:15            [:]       |
+-------------------------------+    +---------------------------------+
```

- **Summary row:** four "bento" stat cards (Display number, caption label). "Needs attention" counts visits with a failed reminder or under 10 minutes left. It is neutral at 0 and red-tinted above 0. Clicking it filters the columns to those visits.
- **Two columns:** Waiting (left, 5 cols) and In interview (right, 7 cols), each with a count header. At 1440 px Waiting shows 1 card per row and In interview shows 2.
- **Sort:** Waiting by check-in time, oldest first. In interview by time left, least first, so urgent cards sit at the top.
- **Card anatomy:** `CandidateCell` (initials avatar, name, role), status badge top right (`ReminderFlag` takes its place when a reminder failed), meta line, interviewer line, timer block (In interview only), footer actions.
- **Card menu (`:`):** View details (opens visit sheet), Change interviewer (Waiting only), Check out.
- **Attention styling:** a card under 10 minutes gets an amber 1 px border; a card with a failed reminder gets a red 1 px border. No pulsing or flashing.
- **Visit sheet:** right `Sheet` with candidate details (email and phone shown to TA), role, interviewer, large timer, reminder timeline (002) and the Check out button (003).
- **Refresh:** refetch every 15 s, local tick every second. An "Updated 14:05" caption sits next to the title; if a refetch fails it turns amber: "Couldn't refresh. Retrying..."

## 2. My candidates (interviewer)

Route: `/` for interviewers. Single column, mobile friendly.

```text
"My candidates"
In interview
+----------------------------------+
| Rahul Kumar                      |
| Backend Engineer                 |
|   1h 12m left        o o 0 of 2  |
| [ Mark interview finished      ] |
+----------------------------------+
Waiting for you
+----------------------------------+
| Priya Shah · Senior Frontend Eng.|
| Checked in 10:42                 |
+----------------------------------+
```

- Shows only visits where they are the interviewer. No email, no phone, no actions on other people's visits.
- Same `CountdownTimer` and `ExtensionDots` as TA cards.

## States

| State | Treatment |
|-------|-----------|
| Nobody on site | `EmptyState` across both columns, `Coffee` icon: "Nobody on site right now" / "Checked-in candidates appear here." + Check in |
| One column empty | Dashed-border placeholder card: "No one waiting" or "No interviews running" |
| Interviewer with nothing | `EmptyState`: "No candidates assigned to you right now" |
| First load | Skeleton stat cards + 3 skeleton cards per column |

## Done when

- [ ] Time left, extensions and failed reminders are readable from 2 m away at 1440 px.
- [ ] Urgent cards rise to the top of In interview automatically.
- [ ] Cards animate between columns when an interview starts, and respect reduced motion.
- [ ] The interviewer view works at 375 px and hides contact details.
