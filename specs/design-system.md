# TA Interview Portal - Design System

Every module's `design.md` builds on this file. If a module needs something that is not here, add it here first, then use it in the module. Do not create one-off colors, sizes or components inside a module.

Stack: React 18 + Tailwind CSS + shadcn/ui (see each module's `plan.md`). Tokens below are written as shadcn CSS variables so they drop straight into `globals.css` and `tailwind.config`.

## 1. Design direction

The look follows current SaaS admin dashboards (the clean "operations console" style common on Dribbble): light neutral canvas, white cards with thin borders instead of heavy shadows, one confident accent color, generous spacing, and status shown with soft tinted badges.

Principles:

1. **Status at a glance.** TA staff glance at the screen between other tasks. Time left, extensions used and problems must be readable from across a desk.
2. **One primary action per screen.** Each screen has one filled primary button. Everything else is secondary, ghost or in a menu.
3. **Calm by default, loud only when needed.** Neutral colors for normal states. Amber and red appear only when a visit needs attention.
4. **Never color alone.** Every status has a color, an icon and a text label.
5. **Same thing, same look.** A visit status, an outcome, a timer or an interviewer picker looks identical in every module.

## 2. Color tokens

### Base (shadcn variables, HSL)

| Token | Value | Use |
|-------|-------|-----|
| `--background` | `220 20% 98%` | App canvas (#F8F9FB) |
| `--foreground` | `222 47% 11%` | Main text (#0F172A) |
| `--card` | `0 0% 100%` | Cards, tables, dialogs |
| `--muted` | `220 14% 96%` | Table header, subtle fills |
| `--muted-foreground` | `220 9% 46%` | Secondary text, labels |
| `--border` | `220 13% 91%` | All borders and dividers |
| `--input` | `220 13% 87%` | Input borders |
| `--primary` | `243 75% 59%` | Accent: primary buttons, active nav, links (#4F46E5, indigo) |
| `--primary-foreground` | `0 0% 100%` | Text on primary |
| `--ring` | `243 75% 59%` | Focus ring |
| `--destructive` | `0 72% 51%` | Destructive buttons, errors (#DC2626) |

### Status colors

Used only through the shared `StatusBadge`, `OutcomeBadge` and `CountdownTimer` components. Badges use the tint as background and the strong shade as text and icon.

| Meaning | Tint (bg) | Strong (text/icon) | Icon (lucide) |
|---------|-----------|--------------------|---------------|
| Waiting | slate-100 | slate-700 | `Clock` |
| In interview, on time | indigo-50 | indigo-700 | `Mic` |
| In extension 1 or 2 | amber-50 | amber-700 | `TimerReset` |
| Under 10 minutes left | amber-100 | amber-800 | `AlarmClock` |
| Reminder not delivered | red-50 | red-700 | `MailWarning` |
| Finished within 2 hours | emerald-50 | emerald-700 | `CheckCircle2` |
| Finished during an extension | amber-50 | amber-700 | `CheckCircle2` |
| Checked out automatically | red-50 | red-700 | `TimerOff` |
| Left before the interview started | slate-100 | slate-600 | `LogOut` |
| Account active | emerald-50 | emerald-700 | `CircleCheck` |
| Account deactivated | slate-100 | slate-500 | `CircleSlash` |
| Invite pending | sky-50 | sky-700 | `Send` |

All text and icon pairs meet WCAG AA (4.5:1) on their tint.

Dark mode is not in scope. Because every color goes through a token, it can be added later by defining a `.dark` block.

## 3. Typography

- Font: **Inter** (variable), fallback `ui-sans-serif, system-ui`.
- Timers, durations, times and counts use `tabular-nums` so digits do not jump as they change.

| Style | Tailwind | Use |
|-------|----------|-----|
| Display | `text-3xl font-semibold tracking-tight` | Big numbers on summary cards, big countdown |
| Page title | `text-2xl font-semibold tracking-tight` | One per page, in `PageHeader` |
| Section title | `text-lg font-semibold` | Card and dialog titles |
| Body | `text-sm` | Default text, table cells, inputs |
| Label | `text-sm font-medium` | Form labels |
| Caption | `text-xs text-muted-foreground` | Helper text, timestamps, metadata |

## 4. Spacing, radius, elevation

- 4 px grid. Common steps: `gap-2` (8), `gap-4` (16), `gap-6` (24), `p-6` card padding, `gap-8` between page sections.
- Radius: `--radius: 0.75rem` (12 px) for cards and dialogs; inputs and buttons `rounded-lg` (8 px); badges `rounded-full`.
- Elevation: cards use `border` + `shadow-sm` at most. Only popovers, dropdowns and dialogs use `shadow-lg`.

## 5. Layout

### App shell

```text
+----------+-----------------------------------------------------------+
|  Logo    |  Page title                     14:05 IST   [Avatar v]    |
|          +-----------------------------------------------------------+
|  Live    |                                                           |
|  Check in|   page content, max-w-7xl, px-8 py-6                      |
|  History |                                                           |
|  Interv. |                                                           |
|  Team    |                                                           |
|          |                                                           |
|  [<<]    |                                                           |
+----------+-----------------------------------------------------------+
```

- Sidebar: 240 px, collapses to a 64 px icon rail. Active item: `bg-primary/10 text-primary` with a 2 px left bar.
- Top bar: page title on the left; on the right the office clock (time + time zone abbreviation) and the user menu (name, role, Log out).
- Content: `max-w-7xl mx-auto px-8 py-6`.

### Navigation by role

| Item | Admin | TA member | Interviewer |
|------|-------|-----------|-------------|
| Live view | yes | yes | "My candidates" (own only) |
| Check in | yes | yes | no |
| History | yes | yes | "My history" (own only) |
| Interviewers | yes | yes | no |
| Team (TA members) | yes | no | no |

Items a role cannot use are hidden, not disabled.

### Breakpoints

- TA and admin screens are desktop first (designed at 1440, must work at 1280).
- Interviewer screens ("My candidates", "My history") must also work at 375 px wide, because interviewers may open them on a phone. Below 768 px the sidebar becomes a bottom tab bar.

## 6. Shared components

Base components come from shadcn/ui: Button, Input, Label, Select, Command (combobox), Dialog, AlertDialog, Sheet, Tabs, Table, Badge, Card, DropdownMenu, Popover, Calendar, Tooltip, Skeleton, Avatar, Separator, Sonner (toasts).

App components, built once in `frontend/src/components/` and used by every module:

| Component | What it does | Used in |
|-----------|--------------|---------|
| `PageHeader` | Title, optional subtitle, primary action on the right | all |
| `StatusBadge` | Visit status: waiting, in interview, in extension, under 10 min | 001, 002, 004 |
| `OutcomeBadge` | One of the four outcomes | 003, 005 |
| `AccountStatusBadge` | Active, deactivated, invite pending | 001, 006 |
| `CountdownTimer` | Time left as `1h 42m`, switches to `09:58` under 10 min; amber under 10 min; shows "Extension 1 of 2" when extended | 002, 004 |
| `ExtensionDots` | Two dots, filled per extension used, with "1 of 2" label | 002, 004, 005 |
| `ReminderFlag` | Red "Reminder not delivered" pill with tooltip "Tell the candidate in person" | 002, 004 |
| `InterviewerCombobox` | Searchable list of active interviewers (name + email), keyboard friendly | 001, 005 |
| `CandidateCell` | Avatar initials + name + muted second line (role, or email for TA only) | 004, 005 |
| `FilterBar` | Row of filter controls, "Clear filters" link, active filter count | 005 |
| `DateRangePicker` | Popover with two-month calendar and presets (Today, Last 7 days, This month) | 005 |
| `EmptyState` | Icon in a muted circle, one-line title, one-line hint, optional action | all lists |
| `ConfirmDialog` | AlertDialog for irreversible actions; confirm button names the action | 001, 003, 006 |
| `DataTable` | TanStack Table wrapper: sticky header, sortable columns, pagination, row hover, skeleton rows | 001, 005, 006 |

## 7. Interaction patterns

- **Forms:** labels above inputs, helper text below, errors in `text-destructive text-xs` under the field. Validate on blur and on submit. The submit button shows a spinner and is disabled while saving.
- **Server refusals** (for example 409 "already on site") appear as an inline `Alert` at the top of the form with a link to the thing that blocked it, not as a toast.
- **Success:** a toast at the bottom right, auto-dismiss after 4 seconds, e.g. "Priya Shah checked in".
- **Irreversible actions** (checkout, deactivate, mark interview finished) always go through `ConfirmDialog`. The confirm button repeats the action: "Check out", not "OK".
- **Side panels:** details and edits open in a right `Sheet` (480 px) so the list stays visible behind.
- **Loading:** skeletons shaped like the content, never a full-page spinner. Lists keep showing old data while refreshing.
- **Empty states:** always say what would appear here and how to make it appear.
- **Live data:** screens with timers refetch every 15 seconds and tick locally every second between fetches.
- **Motion:** 150 to 200 ms ease-out for hovers, popovers and sheets. Cards that move between live-view columns animate their position. Respect `prefers-reduced-motion`.

## 8. Time and text formats

- Every time is shown in the office time zone, with the abbreviation in the top bar only.
- Clock time: `14:05`. Date: `14 Dec 2026`. Date and time: `14 Dec, 14:05`.
- Duration: `1h 42m`; under 10 minutes the countdown shows `09:58`.
- Names in sentence case; buttons are verbs ("Check in", "Start interview", "Check out").
- Copy is short and plain. No exclamation marks, no blame ("Wrong password" not "You entered a wrong password").

## 9. Accessibility checklist

- AA contrast for all text, icons and focus rings.
- Visible focus ring on every interactive element: `ring-2 ring-ring ring-offset-2`.
- Full keyboard use: comboboxes, dialogs, tables and the date picker.
- Status never by color alone (icon + label).
- Countdowns are not announced every second. An `aria-live="polite"` region announces only at 10 minutes left, at each extension and at automatic checkout.
- Hit targets at least 40 px on desktop and 44 px on interviewer mobile screens.

## 10. Module design docs

| Module | Design doc |
|--------|------------|
| 001 Visit Check-in | [design.md](001-visit-check-in/design.md) |
| 002 Interview Timer & Extensions | [design.md](002-interview-timer/design.md) |
| 003 Visit Checkout & Outcome | [design.md](003-visit-checkout/design.md) |
| 004 Live View | [design.md](004-live-view/design.md) |
| 005 Visit History & Records | [design.md](005-visit-history/design.md) |
| 006 Login & Accounts | [design.md](006-login-accounts/design.md) |
