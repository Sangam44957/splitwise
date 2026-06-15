# AI_CONTEXT.md — Shared Expenses App (Splitwise-Inspired)

> **Purpose:** This file is the single source of truth for the entire project.
> Every engineering decision, schema design, API contract, and product rule is captured here.
> Another developer or AI agent must be able to rebuild a functionally identical app from this file alone.
> Update this file every time requirements, schema, logic, or architecture changes.

---

## 0. How to Use This File

You are a junior engineer helping build this project.

Rules you must follow before writing a single line of code:

1. Read this file completely before doing anything.
2. Do not assume requirements. If something is unclear, ask.
3. Do not jump to implementation before confirming scope.
4. Every decision you make must be traceable back to a rule in this file.
5. If a rule in this file conflicts with common practice, this file wins.
6. When code is written, update this file to reflect what changed and why.
7. Never silently skip an edge case. Surface it.

---

## 1. Project Overview

### 1.1 What We Are Building

A shared expenses management web application for small groups — inspired by Splitwise — with a critical data import pipeline.

This app is for a real household: Aisha, Rohan, Priya, Meera, Dev, and Sam. They tracked expenses in a spreadsheet that is messy. We are replacing that spreadsheet with a proper app and importing its data correctly.

### 1.2 The Two Problems We Are Solving

**Problem A: App**
Build a working Splitwise-like app with login, groups, expenses, settlements, and balances.

**Problem B: Import**
Ingest a messy CSV file (`expenses_export.csv`) without hand-editing it. The importer must detect every data problem, surface it to the user, handle it according to a documented policy, and generate an import report.

### 1.3 What Makes This Different From a Generic Splitwise Clone

- Group membership is time-scoped. Meera left. Sam joined. Expenses must respect who was active on a given date.
- Currency is real. Some expenses are in USD. They must be converted to INR at a documented rate, not assumed to be rupees.
- Balances are never stored. They are always computed from raw transactions so every number is traceable.
- Anomalies are never silently fixed. Every data problem is surfaced, and the user approves the resolution.
- The "Explain Balance" feature lets any user trace exactly which expenses form their balance.

---

## 2. Users and Personas

### 2.1 Household Members

| Name  | Status         | Active Period         |
|-------|----------------|-----------------------|
| Aisha | Active         | Feb 1 onward          |
| Rohan | Active         | Feb 1 onward          |
| Priya | Active         | Feb 1 onward          |
| Meera | Left           | Feb 1 – Mar 31        |
| Dev   | Guest (trip)   | Appears in trip data  |
| Sam   | Joined later   | Apr 15 onward         |

### 2.2 User Needs (From Assignment)

- **Aisha:** "One number per person. Who pays whom, how much, done."
  → Settlement summary screen showing net balances and minimum transactions.

- **Rohan:** "If the app says I owe ₹2,300, I want to see exactly which expenses make that up."
  → Explain Balance feature: tap a balance and see a full ledger trace.

- **Priya:** "Half the trip was in dollars. The sheet pretends a dollar is a rupee."
  → Currency conversion. USD → INR at documented exchange rate. Store original + converted.

- **Sam:** "I moved in mid-April. Why would March electricity affect my balance?"
  → Membership history. Expenses before Sam's join date do not include Sam.

- **Meera:** "Clean up the duplicates, but I want to approve anything the app deletes or changes."
  → Anomaly approval workflow. Nothing is auto-deleted. Every change requires user approval.

---

## 3. Product Scope

### 3.1 In Scope (Must Ship)

- [x] Login and registration
- [x] Create and manage groups
- [x] Time-scoped group membership (join date, leave date)
- [x] Create and manage expenses
- [x] Support split types: equal, unequal, percentage, by share
- [x] Settle debts / record payments
- [x] Group-wise balance summary
- [x] Individual balance summary with trace (Explain Balance)
- [x] Import `expenses_export.csv` through the app UI
- [x] Anomaly detection, review queue, and approval workflow
- [x] Import report (downloadable)
- [x] Currency conversion (USD → INR)
- [x] Activity feed per group
- [x] Dark mode
- [x] Command palette (Ctrl+K)
- [x] API documentation (Swagger via drf-spectacular)

### 3.2 Out of Scope (Explicitly Not Building)

- Real-time WebSocket chat (too complex to defend in interview; replaced by React Query polling)
- Microservices, Kafka, Redis, Kubernetes (overkill, hard to explain live)
- Next.js SSR (not needed; no SEO or server components required)
- Double-entry bookkeeping (too complex for interview; using simplified ledger instead)
- Multiple currency output (all balances rendered in INR)
- Push notifications
- Mobile native app
- Email notifications
- PDF receipts for individual expenses

---

## 4. Tech Stack

### 4.1 Backend

| Technology           | Version  | Reason                                                              |
|----------------------|----------|---------------------------------------------------------------------|
| Python               | 3.11+    | Stable. Matches JD ecosystem.                                       |
| Django               | 5.x      | JD explicitly mentions Django. Fast dev. Built-in admin. Migrations.|
| Django REST Framework| 3.15+    | Clean API design. Serializers. Permissions. Pagination.             |
| PostgreSQL           | 15+      | Required relational DB. JSONB. Transactions. Constraints.           |
| Django Simple JWT    | Latest   | Stateless auth. Access + refresh tokens. Frontend-friendly.         |
| drf-spectacular      | Latest   | Auto-generates OpenAPI/Swagger docs. Shows API professionalism.     |
| Pytest + pytest-django| Latest  | Clean tests. More readable than unittest.                           |
| python-decouple      | Latest   | Environment variable management.                                    |
| Pillow               | Latest   | For any image handling in admin.                                    |
| psycopg2-binary      | Latest   | PostgreSQL adapter.                                                 |
| django-cors-headers  | Latest   | CORS for frontend-backend communication.                            |

### 4.2 Frontend

| Technology     | Version  | Reason                                                               |
|----------------|----------|----------------------------------------------------------------------|
| React          | 18+      | JD requirement. Component model.                                     |
| TypeScript     | 5+       | Type safety. Professional. Easier to refactor.                       |
| Vite           | 5+       | Fast. Simple config. No Next.js SSR overhead.                        |
| Tailwind CSS   | 3+       | Utility-first styling. Fast to write. Easy to customize.             |
| shadcn/ui      | Latest   | Component library built on Radix UI. Looks handcrafted, not AI.      |
| React Query    | v5       | API state management. Optimistic updates. Caching. Invalidation.     |
| Axios          | Latest   | HTTP client. Interceptors for JWT refresh.                           |
| Sonner         | Latest   | Toast notifications. Minimal. Clean.                                 |
| cmdk           | Latest   | Command palette (Ctrl+K). Feels premium.                             |
| Framer Motion  | Latest   | Subtle animations: import progress, expandable balance trace, feeds. |
| Recharts       | Latest   | One balance overview chart. Nothing more.                            |
| React Router   | v6       | Client-side routing.                                                 |
| date-fns       | Latest   | Date formatting and parsing.                                         |
| zustand        | Latest   | Light global state (auth token, current user).                       |

### 4.3 Deployment

| Service          | What it hosts         | Why                                           |
|------------------|-----------------------|-----------------------------------------------|
| Render           | Django backend        | Free tier. Easy deploys. Persistent DB addon. |
| Neon PostgreSQL  | Database              | Serverless Postgres. Free tier. Render addon. |
| Vercel           | React frontend        | Free. Git-based deploys. Instant preview URLs.|

### 4.4 Monorepo Structure

```
splitwise/
├── backend/
│   ├── manage.py
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py
│   │   │   ├── development.py
│   │   │   └── production.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── users/
│   │   ├── groups/
│   │   ├── expenses/
│   │   ├── settlements/
│   │   ├── imports/
│   │   └── balances/
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   │   ├── ui/          ← shadcn/ui components
│   │   │   ├── layout/
│   │   │   └── features/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── store/
│   │   ├── types/
│   │   └── lib/
│   ├── index.html
│   ├── vite.config.ts
│   └── package.json
├── AI_CONTEXT.md
├── README.md
├── SCOPE.md
├── DECISIONS.md
├── BUILD_PLAN.md
└── AI_USAGE.md
```

---

## 5. Database Schema

### 5.1 Core Principle

**Balances are NEVER stored.**
Balances are always computed on demand from: expenses + expense_participants + settlements.
This makes every number traceable and eliminates sync bugs.

### 5.2 Tables

#### `users`
```sql
CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email         VARCHAR(255) UNIQUE NOT NULL,
    name          VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    avatar_url    VARCHAR(500),
    created_at    TIMESTAMPTZ DEFAULT now(),
    updated_at    TIMESTAMPTZ DEFAULT now()
);
```

#### `groups`
```sql
CREATE TABLE groups (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(100) NOT NULL,
    description TEXT,
    currency    VARCHAR(3) DEFAULT 'INR',
    created_by  UUID REFERENCES users(id),
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
);
```

#### `group_memberships`
```sql
CREATE TABLE group_memberships (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    group_id   UUID REFERENCES groups(id) ON DELETE CASCADE,
    user_id    UUID REFERENCES users(id) ON DELETE CASCADE,
    joined_at  DATE NOT NULL,
    left_at    DATE,                   -- NULL means still active
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE (group_id, user_id, joined_at)
);
```
**Rule:** To check if a user was active on a given date:
```sql
joined_at <= expense_date AND (left_at IS NULL OR left_at >= expense_date)
```

#### `exchange_rates`
```sql
CREATE TABLE exchange_rates (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    from_currency VARCHAR(3) NOT NULL,
    to_currency   VARCHAR(3) NOT NULL DEFAULT 'INR',
    rate          NUMERIC(12, 6) NOT NULL,
    effective_date DATE NOT NULL,
    source        VARCHAR(100) DEFAULT 'manual',
    UNIQUE (from_currency, to_currency, effective_date)
);
```
**Seed data:** USD → INR = 86.75 (documented fixed rate for import).

#### `expenses`
```sql
CREATE TABLE expenses (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    group_id         UUID REFERENCES groups(id) ON DELETE CASCADE,
    description      VARCHAR(255) NOT NULL,
    paid_by          UUID REFERENCES users(id),
    total_amount     NUMERIC(12, 2) NOT NULL,   -- always in group currency (INR)
    original_amount  NUMERIC(12, 4),             -- original before conversion
    original_currency VARCHAR(3) DEFAULT 'INR',
    exchange_rate    NUMERIC(12, 6),             -- rate used at import time
    split_type       VARCHAR(20) NOT NULL,        -- equal | unequal | percentage | share
    expense_date     DATE NOT NULL,
    notes            TEXT,
    is_deleted       BOOLEAN DEFAULT FALSE,
    imported_from    UUID REFERENCES import_jobs(id),
    created_by       UUID REFERENCES users(id),
    created_at       TIMESTAMPTZ DEFAULT now(),
    updated_at       TIMESTAMPTZ DEFAULT now(),
    CONSTRAINT valid_split_type CHECK (split_type IN ('equal','unequal','percentage','share'))
);
```

#### `expense_participants`
```sql
CREATE TABLE expense_participants (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    expense_id       UUID REFERENCES expenses(id) ON DELETE CASCADE,
    user_id          UUID REFERENCES users(id),
    share_value      NUMERIC(12, 4),   -- raw share/percentage/amount depending on split_type
    calculated_amount NUMERIC(12, 2) NOT NULL,  -- final INR amount this user owes
    created_at       TIMESTAMPTZ DEFAULT now()
);
```
**Rule:** Sum of all `calculated_amount` per expense must equal `expenses.total_amount`. Enforce at application layer.

#### `settlements`
```sql
CREATE TABLE settlements (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    group_id     UUID REFERENCES groups(id),
    paid_by      UUID REFERENCES users(id),
    paid_to      UUID REFERENCES users(id),
    amount       NUMERIC(12, 2) NOT NULL,
    currency     VARCHAR(3) DEFAULT 'INR',
    settled_at   DATE NOT NULL,
    notes        TEXT,
    imported_from UUID REFERENCES import_jobs(id),
    created_by   UUID REFERENCES users(id),
    created_at   TIMESTAMPTZ DEFAULT now()
);
```

#### `import_jobs`
```sql
CREATE TABLE import_jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    group_id        UUID REFERENCES groups(id),
    uploaded_by     UUID REFERENCES users(id),
    file_name       VARCHAR(255),
    status          VARCHAR(20) DEFAULT 'pending',   -- pending | processing | needs_review | completed | failed
    total_rows      INTEGER DEFAULT 0,
    imported_count  INTEGER DEFAULT 0,
    anomaly_count   INTEGER DEFAULT 0,
    rejected_count  INTEGER DEFAULT 0,
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    report_data     JSONB,
    created_at      TIMESTAMPTZ DEFAULT now(),
    CONSTRAINT valid_status CHECK (status IN ('pending','processing','needs_review','completed','failed'))
);
```

#### `import_anomalies`
```sql
CREATE TABLE import_anomalies (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    import_job_id    UUID REFERENCES import_jobs(id) ON DELETE CASCADE,
    row_number       INTEGER,
    severity         VARCHAR(10) NOT NULL,        -- HIGH | MEDIUM | LOW
    anomaly_type     VARCHAR(50) NOT NULL,
    raw_row          JSONB,                       -- original CSV row stored as-is
    suggested_action VARCHAR(50),                 -- keep_first | convert_settlement | flag_review | reject | use_fx_rate | etc.
    approved_action  VARCHAR(50),                 -- filled in by user
    resolution_notes TEXT,
    resolved_by      UUID REFERENCES users(id),
    resolved_at      TIMESTAMPTZ,
    status           VARCHAR(20) DEFAULT 'pending',  -- pending | approved | rejected | edited
    details          JSONB,                       -- extra metadata about the anomaly
    created_at       TIMESTAMPTZ DEFAULT now(),
    CONSTRAINT valid_severity CHECK (severity IN ('HIGH','MEDIUM','LOW')),
    CONSTRAINT valid_status CHECK (status IN ('pending','approved','rejected','edited'))
);
```

#### `activity_logs`
```sql
CREATE TABLE activity_logs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    group_id    UUID REFERENCES groups(id),
    actor_id    UUID REFERENCES users(id),
    action      VARCHAR(100) NOT NULL,  -- e.g. "added_expense", "settled_debt", "imported_csv"
    target_id   UUID,                  -- expense_id, settlement_id, etc.
    target_type VARCHAR(50),
    metadata    JSONB,
    created_at  TIMESTAMPTZ DEFAULT now()
);
```

### 5.3 Django Model → Table Mapping

Each table maps 1:1 to a Django model in its respective app:

| Table                | Django App  | Model Name          |
|----------------------|-------------|---------------------|
| users                | users       | User                |
| groups               | groups      | Group               |
| group_memberships    | groups      | GroupMembership     |
| exchange_rates       | expenses    | ExchangeRate        |
| expenses             | expenses    | Expense             |
| expense_participants | expenses    | ExpenseParticipant  |
| settlements          | settlements | Settlement          |
| import_jobs          | imports     | ImportJob           |
| import_anomalies     | imports     | ImportAnomaly       |
| activity_logs        | groups      | ActivityLog         |

---

## 6. Split Type Logic

This is the core calculation engine. Every split type must produce a list of `(user_id, calculated_amount)` pairs that sum exactly to the expense total.

### 6.1 Equal Split

```
participants = active members on expense_date
share = total_amount / len(participants)
remainder = total_amount - (round(share, 2) * len(participants))
→ Add remainder to the first participant (payer) to ensure sum correctness
```

### 6.2 Unequal Split

```
Input: {user_id: explicit_amount, ...}
Validation: sum(explicit_amounts) must equal total_amount ± 0.01 (rounding tolerance)
If mismatch > 0.01: reject with error
If mismatch ≤ 0.01: adjust largest share by the difference
```

### 6.3 Percentage Split

```
Input: {user_id: percentage, ...}
Validation: sum(percentages) must equal 100.00 ± 0.01
calculated_amount = (percentage / 100) * total_amount
Rounding: same remainder-to-first rule as equal split
```

### 6.4 Share Split

```
Input: {user_id: shares, ...}  e.g. {A: 2, B: 1, C: 1}
total_shares = sum(all shares)
calculated_amount = (user_shares / total_shares) * total_amount
Rounding: same remainder rule
```

### 6.5 Rounding Rule (Applies to All Types)

```python
# Always apply this pattern:
calculated = [round(raw_share, 2) for each participant]
difference = total_amount - sum(calculated)
calculated[0] += difference   # participant[0] = the expense payer
```

This guarantees: `sum(calculated_amounts) == total_amount` exactly.

---

## 7. Balance Calculation Logic

### 7.1 How It Works

For a given user U in group G:

```
balance = sum of amounts U paid FOR others
        - sum of amounts others paid that U owes
        + sum of settlements where others paid U
        - sum of settlements where U paid others
```

Positive balance: group owes U money (U is owed).
Negative balance: U owes the group money.

### 7.2 Implementation

```python
def compute_balance(user_id, group_id):
    # Amounts paid by user on behalf of others
    paid_for_others = sum(
        e.total_amount - ep_self.calculated_amount
        for e in expenses where e.paid_by == user_id
        for ep_self in expense_participants where ep_self.user_id == user_id and ep_self.expense_id == e.id
    )

    # Amounts user owes from expenses paid by others
    owes_others = sum(
        ep.calculated_amount
        for ep in expense_participants where ep.user_id == user_id
        and expense.paid_by != user_id
    )

    # Settlements received
    received = sum(s.amount for s in settlements where s.paid_to == user_id)

    # Settlements sent
    sent = sum(s.amount for s in settlements where s.paid_by == user_id)

    return paid_for_others - owes_others + received - sent
```

### 7.3 Explain Balance (Ledger Trace)

For Rohan's requirement: every line item contributing to a balance must be returnable as a list.

```python
def explain_balance(user_id, group_id):
    entries = []
    
    for expense in group_expenses:
        if expense.paid_by == user_id:
            others_share = expense.total_amount - get_user_share(user_id, expense)
            entries.append({
                "type": "paid_for_others",
                "description": expense.description,
                "date": expense.expense_date,
                "amount": +others_share  # positive = owed to user
            })
        elif user_in_participants(user_id, expense):
            user_share = get_user_share(user_id, expense)
            entries.append({
                "type": "owes",
                "description": expense.description,
                "date": expense.expense_date,
                "amount": -user_share  # negative = user owes
            })

    for settlement in group_settlements:
        if settlement.paid_to == user_id:
            entries.append({"type": "received", "amount": +settlement.amount, ...})
        if settlement.paid_by == user_id:
            entries.append({"type": "sent", "amount": -settlement.amount, ...})

    return sorted(entries, key=lambda x: x["date"])
```

### 7.4 Minimum Settlement Suggestion (For Aisha)

Use a greedy min-transactions algorithm:
1. Compute net balance for each user.
2. Separate into creditors (positive) and debtors (negative).
3. Pair largest debtor with largest creditor.
4. Record settlement. Reduce balances.
5. Repeat until all balanced.

This produces the minimum number of transactions to settle all debts.

---

## 8. Membership Logic

### 8.1 Rule

An expense dated `D` includes user `U` if and only if:

```
GroupMembership exists where:
    group_id = G
    user_id  = U
    joined_at <= D
    (left_at IS NULL OR left_at >= D)
```

### 8.2 Application

**At expense creation:**
- Active participants are auto-populated based on the expense date.
- User can manually override (e.g., Dev was a guest on a specific trip).

**At import:**
- For each expense row, resolve participants using the above rule.
- If a CSV row lists a participant who was not active on that date, flag as anomaly.

**Examples:**
- Rent March → Meera is included (left Mar 31). Sam is excluded (joined Apr 15).
- Electricity April → Meera excluded. Sam included only if expense date >= Apr 15.

---

## 9. Currency Handling

### 9.1 Rule

All balances are displayed in INR.
When an expense is in a foreign currency, the original values are preserved and a converted INR amount is stored.

### 9.2 Exchange Rate Table

Seed on startup:

```
USD → INR: 86.75  (effective from 2026-01-01, source: fixed_for_import)
```

If an expense is USD and no rate exists for that date, fall back to the closest available rate. Log this as a LOW severity anomaly.

### 9.3 Storage

```
expense.original_amount   = 540.00
expense.original_currency = "USD"
expense.exchange_rate     = 86.75
expense.total_amount      = 46845.00  # what is used in all balance calculations
```

### 9.4 Display

Show both:
```
₹46,845  (540 USD × 86.75)
```

---

## 10. CSV Import Pipeline

### 10.1 Philosophy

A crashed import and a silent guess are both failing answers.
Every problem must be: detected → surfaced → handled with a documented policy → approved by a user.

### 10.2 Pipeline Steps

```
Step 1: Upload
    User uploads expenses_export.csv through the Import Center UI.
    File is stored temporarily. ImportJob created with status = "processing".

Step 2: Parse
    Read CSV using Python csv module (not pandas, to avoid dependency bloat).
    Store each row as raw_row JSONB in import_anomalies before any processing.

Step 3: Normalize
    Strip whitespace from all fields.
    Lowercase names for comparison only (store display names with original casing).
    Normalize amount strings: remove commas, strip currency symbols.
    Attempt date parsing in multiple formats.

Step 4: Validate and Detect Anomalies
    For each row, run all anomaly detectors (described in Section 10.4).
    Each detected anomaly creates an ImportAnomaly record.

Step 5: Surface Anomalies
    ImportJob status changes to "needs_review".
    Import Center UI shows the anomaly queue.

Step 6: User Approval
    User reviews each anomaly.
    For each: Approve suggested action | Edit action | Reject row.

Step 7: Persist
    Approved rows are transformed and saved to expenses / settlements / participants.
    Rejected rows are recorded but not imported.

Step 8: Generate Report
    ImportJob.report_data is populated with summary statistics.
    Report is available for download as JSON or rendered as PDF.
```

### 10.3 Expected CSV Columns

The importer assumes this column order (but detects by header name, not position):

```
date | description | paid_by | amount | currency | split_type | participants | notes
```

Additional columns that may appear: `split_details`, `category`, `duplicate_flag`, `original_currency`

### 10.4 Anomaly Types and Policies

Every anomaly has: a type, a severity, a suggested action, and the user must confirm.

---

#### ANOMALY-01: Duplicate Entry
**Detection:** Two rows have the same `description` (normalized), `date`, `paid_by` (normalized), and `amount` within ±5%.
**Severity:** MEDIUM
**Suggested Action:** Keep the earlier-dated row. Mark the other as duplicate candidate.
**User Options:** Keep first | Keep second | Keep both | Reject both
**Policy:** User always decides. Never auto-delete.

---

#### ANOMALY-02: Settlement Disguised as Expense
**Detection:** Row where description or notes contains: "paid back", "paid to", "returned", "reimburse", "refund of", "clearing", "settle" AND split_type is missing or "equal" with only 2 participants.
**Severity:** HIGH
**Suggested Action:** Convert to Settlement record instead of Expense.
**User Options:** Convert to settlement | Keep as expense | Reject
**Policy:** Suggest conversion. User confirms.

---

#### ANOMALY-03: Negative Amount
**Detection:** amount field parses to a negative number.
**Severity:** HIGH
**Suggested Action:** If notes indicate refund/cancellation → treat as refund (negate the split). Otherwise → flag for manual review.
**User Options:** Accept as refund | Accept as expense (abs value) | Reject
**Policy:** Never silently negate. User decides.

---

#### ANOMALY-04: Ambiguous Date
**Detection:** Date string can be parsed as either MM/DD/YYYY or DD/MM/YYYY and both interpretations are valid calendar dates. Example: "04/05/2026" could be Apr 5 or May 4.
**Severity:** HIGH
**Suggested Action:** Surface both interpretations. Ask user to pick.
**User Options:** [Apr 5, 2026] | [May 4, 2026] | Reject
**Policy:** Never guess. Always ask on ambiguous dates.

---

#### ANOMALY-05: Unparseable Date
**Detection:** Date field cannot be parsed with any of: YYYY-MM-DD, DD/MM/YYYY, MM/DD/YYYY, DD-MMM-YYYY, D MMM YYYY.
**Severity:** HIGH
**Suggested Action:** Reject the row.
**User Options:** Reject | Enter date manually
**Policy:** Reject by default unless user provides a date.

---

#### ANOMALY-06: Missing Paid By
**Detection:** `paid_by` field is empty, null, "unknown", "can't remember", "?", or similar.
**Severity:** HIGH
**Suggested Action:** Reject the row.
**User Options:** Reject | Assign payer manually
**Policy:** Cannot import without knowing who paid.

---

#### ANOMALY-07: Unknown User Name
**Detection:** A name in `paid_by` or `participants` does not match any known user in the system (case-insensitive, trimmed).
**Severity:** MEDIUM
**Suggested Action:** Show closest match if available. Ask user to map the name to a system user.
**User Options:** Map to [existing user] | Create new user | Reject row
**Policy:** Show a fuzzy match suggestion. User confirms the mapping.

---

#### ANOMALY-08: Currency Missing
**Detection:** `currency` field is empty or null AND amount looks like it could be non-INR (e.g., non-integer, noted as trip expense).
**Severity:** MEDIUM
**Suggested Action:** Default to INR and flag.
**User Options:** Accept as INR | Assign currency manually
**Policy:** Default to INR with flag. Never silently assume foreign currency.

---

#### ANOMALY-09: Currency Mismatch (USD Treated as INR)
**Detection:** `currency` is USD but no conversion has been applied in the CSV (amount looks like raw USD not rupees).
**Severity:** HIGH
**Suggested Action:** Apply documented exchange rate (USD 1 = INR 86.75).
**User Options:** Apply FX rate (show converted amount) | Enter custom rate | Reject
**Policy:** Apply documented rate, show converted value, store both original and converted.

---

#### ANOMALY-10: Amount Formatting Issues
**Detection:** Amount contains commas (e.g., "1,200"), trailing zeros that affect precision (e.g., "899.995"), currency symbols (e.g., "₹500"), or spaces.
**Severity:** LOW
**Suggested Action:** Normalize: strip commas and symbols, round to 2 decimal places.
**User Options:** Accept normalized (show old vs new) | Reject
**Policy:** Auto-normalize LOW severity but show the change for confirmation.

---

#### ANOMALY-11: Split Mismatch
**Detection:** `split_type` says "equal" but `split_details` contains explicit unequal amounts. OR `split_type` says "percentage" but percentages do not sum to 100.
**Severity:** MEDIUM
**Suggested Action:** If split_details are present and internally consistent, trust split_details and override split_type.
**User Options:** Trust split_details | Trust split_type | Reject
**Policy:** Surface conflict. User picks which column wins.

---

#### ANOMALY-12: Membership Date Conflict
**Detection:** An expense date falls outside the membership window for one or more listed participants. E.g., Sam listed as participant on a March expense (Sam joined Apr 15).
**Severity:** MEDIUM
**Suggested Action:** Exclude the out-of-window participant from the split.
**User Options:** Exclude member | Include anyway (override) | Reject row
**Policy:** Suggest exclusion. User can override.

---

#### ANOMALY-13: Zero Amount
**Detection:** `amount` is 0 or parses to 0.
**Severity:** LOW
**Suggested Action:** Reject.
**User Options:** Reject | Keep as record with zero amount
**Policy:** Reject by default. Zero-amount expenses distort participant lists.

---

#### ANOMALY-14: Duplicate with Different Amount (Conflicting Duplicates)
**Detection:** Same description, date, paid_by but amounts differ by more than 5%.
**Severity:** HIGH
**Suggested Action:** Show both rows side by side. Ask which is correct.
**User Options:** Keep first | Keep second | Keep both | Reject both
**Policy:** Never auto-resolve conflicting amounts. Always ask.

---

#### ANOMALY-15: Row Identified as Already-Recorded Settlement
**Detection:** Description contains "settlement" or "debt settled" and exactly two participants.
**Severity:** MEDIUM
**Suggested Action:** Convert to Settlement record.
Same as ANOMALY-02 but triggered by keyword "settlement" specifically.

---

### 10.5 Import Report Format

Generated after all anomalies are resolved:

```json
{
  "import_job_id": "uuid",
  "file_name": "expenses_export.csv",
  "imported_at": "2026-06-14T10:00:00Z",
  "total_rows": 42,
  "imported": 31,
  "converted_to_settlements": 2,
  "rejected": 3,
  "anomalies_detected": 8,
  "anomalies_by_severity": {
    "HIGH": 3,
    "MEDIUM": 3,
    "LOW": 2
  },
  "anomalies": [
    {
      "row_number": 7,
      "type": "DUPLICATE_ENTRY",
      "severity": "MEDIUM",
      "description": "Dinner at Marina Bites",
      "suggested_action": "keep_first",
      "approved_action": "keep_first",
      "resolved_by": "Meera"
    }
  ]
}
```

This is downloadable from the Import Center as JSON and also rendered as a human-readable page.

---

## 11. API Design

### 11.1 Base URL

```
Development: http://localhost:8000/api/v1/
Production:  https://your-render-app.onrender.com/api/v1/
```

### 11.2 Authentication

All endpoints except `/auth/register/` and `/auth/login/` require:
```
Authorization: Bearer <access_token>
```

JWT access token expires in 60 minutes.
JWT refresh token expires in 7 days.

### 11.3 Endpoints

#### Auth
```
POST   /auth/register/          → Register new user
POST   /auth/login/             → Login, returns access + refresh tokens
POST   /auth/token/refresh/     → Refresh access token
POST   /auth/logout/            → Blacklist refresh token
GET    /auth/me/                → Get current user profile
PATCH  /auth/me/                → Update profile
```

#### Groups
```
GET    /groups/                 → List groups for current user
POST   /groups/                 → Create group
GET    /groups/{id}/            → Group detail
PATCH  /groups/{id}/            → Update group
DELETE /groups/{id}/            → Soft delete group

GET    /groups/{id}/members/    → List members with membership dates
POST   /groups/{id}/members/    → Add member (with join date)
PATCH  /groups/{id}/members/{user_id}/  → Update member (set leave date)
DELETE /groups/{id}/members/{user_id}/  → Remove member (set leave date = today)

GET    /groups/{id}/activity/   → Activity feed for group (paginated)
GET    /groups/{id}/balances/   → All member balances for this group
GET    /groups/{id}/settlements/suggest/ → Minimum settlement suggestions
```

#### Expenses
```
GET    /groups/{id}/expenses/         → List expenses for group (paginated, filterable)
POST   /groups/{id}/expenses/         → Create expense
GET    /groups/{id}/expenses/{eid}/   → Expense detail with participants
PATCH  /groups/{id}/expenses/{eid}/   → Update expense
DELETE /groups/{id}/expenses/{eid}/   → Soft delete expense

GET    /expenses/{eid}/participants/  → List participants
```

#### Settlements
```
GET    /groups/{id}/settlements/      → List settlements
POST   /groups/{id}/settlements/      → Record settlement
GET    /groups/{id}/settlements/{sid}/ → Settlement detail
DELETE /groups/{id}/settlements/{sid}/ → Soft delete settlement
```

#### Balances
```
GET    /groups/{id}/balances/                → Group-level: all member net balances
GET    /groups/{id}/balances/{user_id}/      → User net balance in group
GET    /groups/{id}/balances/{user_id}/explain/ → Ledger trace for user (Explain Balance)
```

#### Imports
```
POST   /imports/upload/                     → Upload CSV, start import job
GET    /imports/{job_id}/                   → Import job status
GET    /imports/{job_id}/anomalies/         → List anomalies for this job
PATCH  /imports/{job_id}/anomalies/{aid}/  → Approve/edit/reject anomaly
POST   /imports/{job_id}/execute/           → Execute approved import
GET    /imports/{job_id}/report/            → Get import report
GET    /imports/{job_id}/report/download/  → Download report as JSON
```

#### Exchange Rates
```
GET    /exchange-rates/     → List all rates
POST   /exchange-rates/     → Add rate (admin)
```

### 11.4 Response Format

All responses follow:
```json
{
  "success": true,
  "data": {},
  "message": "optional message",
  "errors": null
}
```

Error responses:
```json
{
  "success": false,
  "data": null,
  "errors": {
    "field_name": ["error message"],
    "non_field_errors": ["global error"]
  }
}
```

### 11.5 Pagination

All list endpoints are paginated:
```json
{
  "count": 42,
  "next": "url",
  "previous": null,
  "results": []
}
```

Default page size: 20.

---

## 12. Frontend Structure

### 12.1 Pages and Routes

```
/                     → Redirect to /login or /dashboard
/login                → Login page
/register             → Register page
/dashboard            → Main dashboard with balance overview
/groups               → Group list
/groups/new           → Create group
/groups/:id           → Group detail (expenses, members, balances)
/groups/:id/expenses/new   → Add expense
/groups/:id/expenses/:eid  → Expense detail
/groups/:id/settle    → Record settlement
/groups/:id/import    → Import Center
/groups/:id/import/:jobId  → Import job: anomaly review + report
/profile              → User profile
```

### 12.2 Key Components

```
src/
├── components/
│   ├── ui/                          ← shadcn/ui (Button, Card, Dialog, Table, etc.)
│   ├── layout/
│   │   ├── AppLayout.tsx            ← Sidebar + header wrapper
│   │   ├── Sidebar.tsx
│   │   ├── Header.tsx
│   │   └── CommandPalette.tsx       ← cmdk, opens on Ctrl+K
│   └── features/
│       ├── expenses/
│       │   ├── ExpenseCard.tsx
│       │   ├── AddExpenseForm.tsx
│       │   └── SplitTypeSelector.tsx
│       ├── balances/
│       │   ├── BalanceSummaryCard.tsx
│       │   ├── BalanceChart.tsx      ← Recharts, one chart only
│       │   └── ExplainBalance.tsx    ← Ledger trace, Framer Motion expand
│       ├── import/
│       │   ├── ImportCenter.tsx
│       │   ├── AnomalyQueue.tsx
│       │   ├── AnomalyCard.tsx
│       │   └── ImportReport.tsx
│       ├── groups/
│       │   ├── MembershipTimeline.tsx
│       │   └── MemberBadge.tsx
│       └── settlements/
│           └── SettlementForm.tsx
```

### 12.3 State Management

- **Zustand:** auth token, current user object, theme preference.
- **React Query:** all server state (expenses, balances, anomalies, members).
- **Local state (useState):** form fields, modal open/close.

### 12.4 React Query Patterns

```typescript
// Expense list
const { data, isLoading } = useQuery({
  queryKey: ['expenses', groupId],
  queryFn: () => api.getExpenses(groupId),
})

// Add expense (optimistic update)
const mutation = useMutation({
  mutationFn: api.createExpense,
  onMutate: async (newExpense) => {
    await queryClient.cancelQueries({ queryKey: ['expenses', groupId] })
    const previous = queryClient.getQueryData(['expenses', groupId])
    queryClient.setQueryData(['expenses', groupId], (old) => [...old, newExpense])
    return { previous }
  },
  onError: (err, variables, context) => {
    queryClient.setQueryData(['expenses', groupId], context.previous)
  },
  onSettled: () => {
    queryClient.invalidateQueries({ queryKey: ['expenses', groupId] })
    queryClient.invalidateQueries({ queryKey: ['balances', groupId] })
  },
})
```

### 12.5 Axios Configuration

```typescript
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  headers: { 'Content-Type': 'application/json' },
})

// Request interceptor: attach access token
api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Response interceptor: refresh on 401
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // attempt token refresh
      // if refresh fails, redirect to /login
    }
    return Promise.reject(error)
  }
)
```

### 12.6 Animation Rules (Framer Motion)

Only animate these, nothing else:

1. **Import progress steps:** slide in sequentially as each step completes.
2. **Explain Balance drawer:** expand smoothly from collapsed to full list.
3. **Activity feed items:** fade-in stagger on load.
4. **Toast/Sonner:** handled by library, no manual animation.

Do NOT animate: buttons, form inputs, navbars, tables.

### 12.7 Dark Mode

Use Tailwind's `dark:` classes.
Toggle stored in zustand, persisted to localStorage.
Apply class `dark` to `<html>` element.

---

## 13. Django Backend Structure

### 13.1 App Organization

```
backend/apps/
├── users/
│   ├── models.py         ← Custom User model
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── groups/
│   ├── models.py         ← Group, GroupMembership, ActivityLog
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── expenses/
│   ├── models.py         ← Expense, ExpenseParticipant, ExchangeRate
│   ├── serializers.py
│   ├── views.py
│   ├── services.py       ← Split calculation logic (not in views)
│   ├── urls.py
│   └── tests.py
├── settlements/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── balances/
│   ├── services.py       ← Balance computation, explain balance, min settlements
│   ├── views.py
│   ├── serializers.py
│   └── tests.py
└── imports/
    ├── models.py         ← ImportJob, ImportAnomaly
    ├── serializers.py
    ├── views.py
    ├── pipeline.py       ← ETL pipeline: parse → validate → detect → surface
    ├── anomaly_detectors.py  ← One function per anomaly type
    ├── normalizers.py    ← Amount, date, name normalization
    ├── urls.py
    └── tests.py
```

### 13.2 Key Service Pattern

Business logic goes in `services.py`, not in `views.py`.

```python
# expenses/services.py
def calculate_splits(expense, split_type, participants_data):
    """
    Returns list of (user_id, calculated_amount) tuples.
    Guarantees sum == expense.total_amount.
    """
    ...

# balances/services.py
def get_group_balances(group_id):
    """
    Returns {user_id: net_balance} for all members.
    Calls no HTTP. Pure DB queries.
    """
    ...

def explain_balance(user_id, group_id):
    """
    Returns ordered list of ledger entries contributing to user's balance.
    """
    ...

def suggest_settlements(group_id):
    """
    Greedy min-transactions algorithm.
    Returns list of {from, to, amount}.
    """
    ...
```

### 13.3 Django Admin Configuration

Register all models in admin.py. This gives a free anomaly review dashboard.

For `ImportAnomaly` admin: Add list_filter on severity and status. Add action to bulk-approve LOW severity anomalies.

For `ImportJob` admin: Inline view of anomalies.

---

## 14. Import Pipeline — Anomaly Detector Pattern

Each anomaly detector is an independent function:

```python
# imports/anomaly_detectors.py

def detect_duplicates(rows: list[dict]) -> list[ImportAnomaly]:
    seen = {}
    anomalies = []
    for i, row in enumerate(rows):
        key = normalize_key(row)
        if key in seen:
            anomalies.append(ImportAnomaly(
                row_number=i+1,
                severity='MEDIUM',
                anomaly_type='DUPLICATE_ENTRY',
                raw_row=row,
                details={'duplicate_of_row': seen[key]},
                suggested_action='keep_first'
            ))
        else:
            seen[key] = i+1
    return anomalies

def detect_settlement_disguised_as_expense(row: dict, idx: int) -> ImportAnomaly | None:
    settlement_keywords = ['paid back', 'paid to', 'returned', 'reimburse', 'clearing', 'settle']
    if any(kw in (row.get('description','') + row.get('notes','')).lower() for kw in settlement_keywords):
        return ImportAnomaly(
            row_number=idx+1,
            severity='HIGH',
            anomaly_type='SETTLEMENT_AS_EXPENSE',
            raw_row=row,
            suggested_action='convert_to_settlement'
        )
    return None

# etc. for each anomaly type
```

Pipeline calls all detectors:
```python
def run_detection(rows):
    anomalies = []
    anomalies.extend(detect_duplicates(rows))
    for i, row in enumerate(rows):
        checks = [
            detect_settlement_disguised_as_expense(row, i),
            detect_negative_amount(row, i),
            detect_ambiguous_date(row, i),
            detect_missing_paid_by(row, i),
            detect_unknown_user(row, i),
            detect_currency_issues(row, i),
            detect_amount_formatting(row, i),
            detect_split_mismatch(row, i),
            detect_membership_conflict(row, i),
            detect_zero_amount(row, i),
        ]
        anomalies.extend(a for a in checks if a is not None)
    return anomalies
```

---

## 15. Tests

### 15.1 What to Test (Priority Order)

```
1. Balance service — equal, unequal, percentage, share splits
2. Membership date logic — who is included on which date
3. Currency conversion — USD → INR at correct rate
4. Duplicate detection — same description, date, payer
5. Settlement detection from keywords
6. Ambiguous date detection
7. Split calculation rounding (sum must always == total)
8. Suggest settlements algorithm
9. Import pipeline — end-to-end with a sample CSV
10. API: expense create → balance changes correctly
```

### 15.2 Test Structure

```python
# expenses/tests.py
class TestEqualSplit:
    def test_three_people_equal(self):
        # 100 / 3 = 33.33, 33.33, 33.34 (remainder to payer)
        ...

    def test_single_person(self):
        # 100 / 1 = 100
        ...

class TestPercentageSplit:
    def test_percentages_sum_to_100(self): ...
    def test_rounding_correction(self): ...

class TestMembershipLogic:
    def test_meera_excluded_after_march(self): ...
    def test_sam_excluded_before_april_15(self): ...

class TestCurrencyConversion:
    def test_usd_to_inr(self): ...
    def test_missing_rate_fallback(self): ...

class TestDuplicateDetector:
    def test_exact_duplicate(self): ...
    def test_case_insensitive(self): ...
    def test_amount_within_5_percent(self): ...
```

---

## 16. Deployment

### 16.1 Environment Variables

Backend (Render):
```
DATABASE_URL=postgresql://...
SECRET_KEY=...
DEBUG=False
ALLOWED_HOSTS=your-app.onrender.com
CORS_ALLOWED_ORIGINS=https://your-app.vercel.app
JWT_ACCESS_TOKEN_LIFETIME_MINUTES=60
JWT_REFRESH_TOKEN_LIFETIME_DAYS=7
```

Frontend (Vercel):
```
VITE_API_URL=https://your-app.onrender.com/api/v1
```

### 16.2 Render Configuration

`render.yaml`:
```yaml
services:
  - type: web
    name: splitwise-backend
    env: python
    buildCommand: pip install -r requirements.txt && python manage.py migrate
    startCommand: gunicorn config.wsgi:application
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: splitwise-db
          property: connectionString
databases:
  - name: splitwise-db
    databaseName: splitwise
    user: splitwise
```

### 16.3 Deployment Checklist

```
[ ] DEBUG = False
[ ] ALLOWED_HOSTS set
[ ] CORS origins set
[ ] Static files: python manage.py collectstatic
[ ] Migrations run
[ ] Superuser created
[ ] Exchange rate seeded (USD 86.75)
[ ] Test import with actual CSV
[ ] All API endpoints reachable from Vercel frontend
[ ] JWT refresh working
[ ] Dark mode persisting
```

---

## 17. Seed Data

On first deploy, seed:

```python
# Seed users
users = [Aisha, Rohan, Priya, Meera, Dev, Sam]

# Seed group
group = Group(name="Flat Expenses", created_by=Aisha)

# Seed memberships
GroupMembership(user=Aisha,  group=group, joined_at=2026-02-01, left_at=None)
GroupMembership(user=Rohan,  group=group, joined_at=2026-02-01, left_at=None)
GroupMembership(user=Priya,  group=group, joined_at=2026-02-01, left_at=None)
GroupMembership(user=Meera,  group=group, joined_at=2026-02-01, left_at=2026-03-31)
GroupMembership(user=Dev,    group=group, joined_at=2026-03-01, left_at=2026-03-31)
GroupMembership(user=Sam,    group=group, joined_at=2026-04-15, left_at=None)

# Seed exchange rates
ExchangeRate(from_currency='USD', to_currency='INR', rate=86.75, effective_date=2026-01-01)
```

---

## 18. Key Engineering Decisions

### DEC-01: Ledger vs. Stored Balances
**Decision:** Compute balances on demand, never store them.
**Why:** Every balance must be fully traceable (Rohan's requirement). Stored balances create sync bugs and are harder to audit.
**Trade-off:** Slightly slower on large datasets, acceptable for household scale.

### DEC-02: Django over Node
**Decision:** Use Django + DRF.
**Why:** JD explicitly mentions Django. Built-in admin. Migrations. ORM is excellent for time-scoped membership queries.
**Trade-off:** More opinionated than Node, but faster for this use case.

### DEC-03: No Double-Entry Bookkeeping
**Decision:** Use simplified ledger (expenses + participants + settlements).
**Why:** Double-entry is correct for accounting systems but introduces accounts/journals/debits/credits that are hard to explain in a 45-minute interview.
**Trade-off:** Less rigorous but fully explainable and correct for household splitting.

### DEC-04: Anomaly Approval Workflow
**Decision:** No anomaly is auto-resolved. Every detected issue requires user approval.
**Why:** Meera explicitly said "I want to approve anything the app deletes or changes."
**Trade-off:** Slower import for large files, but correct for auditable data.

### DEC-05: React Query Polling Instead of WebSockets
**Decision:** Use React Query's refetch interval (30 seconds) instead of WebSockets.
**Why:** Import correctness was the priority. WebSocket adds operational complexity, harder to deploy and defend.
**Trade-off:** Not truly real-time. Acceptable for a household app.

### DEC-06: Fixed Exchange Rate
**Decision:** Seed one USD→INR rate (86.75) rather than calling a live FX API.
**Why:** Live API adds deployment complexity and failure modes. Rate documented and transparent. Low severity anomaly logged when rate is applied.
**Trade-off:** Rate may not match the actual expense date. Acceptable for an assignment.

### DEC-07: Membership Windows Not Booleans
**Decision:** Store joined_at and left_at rather than a boolean is_active.
**Why:** Handles historical correctness. Sam's issue and Meera's issue both solved by this single design.
**Trade-off:** Slightly more complex queries. Worth it.

### DEC-08: shadcn/ui Over Bootstrap or Plain Tailwind
**Decision:** Use shadcn/ui component library.
**Why:** Components look handcrafted. Not AI-template-looking. Composable. Accessible. Matches Radix primitives.
**Trade-off:** Slightly more setup than a CDN-based library.

---

## 19. Known Limitations

1. Exchange rate is fixed. In production, this production would connect to an FX API with date-specific rates.
2. Balances are recomputed on every request. Acceptable at household scale; would need caching at production scale.
3. Import handles CSV only. Excel, JSON, or bank statement import are out of scope.
4. No email notifications. In production, settlements and expense additions would trigger email/push.
5. Real-time chat uses polling, not WebSockets. 30-second delay acceptable for this use case.
6. No currency output in anything other than INR. All balances shown in INR regardless of original currency.
7. No multi-group settlement netting (debts are settled per group).

---

## 20. What the AI Should Build First (Order of Implementation)

Follow this order. Do not skip steps. Do not build out of order.

```
Step 1:  Django project setup, settings split (base/dev/prod), database config
Step 2:  Custom User model (users app)
Step 3:  JWT Auth endpoints (register, login, refresh, me)
Step 4:  Groups app: Group model, GroupMembership model, CRUD
Step 5:  ExchangeRate model, seed data migration
Step 6:  Expenses app: Expense model, ExpenseParticipant model
Step 7:  Split calculation service (all 4 types, tested)
Step 8:  Settlements app: Settlement model, CRUD
Step 9:  Balance service: compute_balance, explain_balance, suggest_settlements
Step 10: Balance API endpoints
Step 11: ActivityLog model and endpoint
Step 12: ImportJob, ImportAnomaly models
Step 13: Import pipeline: parser → normalizers → anomaly detectors → surface
Step 14: Import API endpoints
Step 15: drf-spectacular Swagger setup
Step 16: pytest test suite for critical logic (steps 7, 9, 13)
Step 17: React frontend: Vite setup, TypeScript, Tailwind, shadcn/ui install
Step 18: Auth pages (login, register), zustand store, axios interceptor
Step 19: Layout: Sidebar, Header, CommandPalette (cmdk)
Step 20: Dashboard page with balance chart (Recharts)
Step 21: Group list, Group detail page
Step 22: Add Expense form with all split types
Step 23: Balances page, ExplainBalance drawer (Framer Motion)
Step 24: Settlement form
Step 25: Import Center page: upload → progress → anomaly queue → report
Step 26: Activity feed with fade-in animation
Step 27: Dark mode toggle
Step 28: Deploy backend to Render
Step 29: Deploy frontend to Vercel
Step 30: Seed data, test end-to-end with CSV, write docs
```

---

## 21. Prompting Rules for the AI

When asking the AI to implement something:

1. Give it this file as context first.
2. Reference specific section numbers. Example: "Implement Step 7 from Section 20. Follow Section 6 for split logic."
3. After every file it writes, review it. Do not commit unread code.
4. When the AI makes an error, document it in AI_USAGE.md.
5. If the AI suggests storing balances, reject it. Reference DEC-01.
6. If the AI suggests auto-deleting duplicates, reject it. Reference DEC-04.
7. If the AI suggests WebSockets for chat, reject it. Reference DEC-05.
8. If the AI suggests hardcoding user lists, reject it. All users must be in the DB.

---

## 22. Changelog

| Date       | Change                             | Section Affected |
|------------|------------------------------------|------------------|
| 2026-06-14 | Initial version created            | All              |
| 2026-06-14 | Added Section 23 for Production Hardening    | 23               |
|            | (Update this table as you build)   |                  |

---

## 23. Production Hardening Requirements

To ensure the platform operates reliably at scale and handles financial data securely, the following four production-grade mechanisms are strictly required:

### 23.1 Security: Rate Limiting & Throttling
All authentication endpoints (`/auth/login/`, `/auth/register/`) must be protected by IP-based rate limiting (e.g., via `django-ratelimit`) to mitigate brute-force and Denial-of-Service (DoS) attacks.

### 23.2 Data Integrity: Transactional Guarantees
Any business logic that performs multiple database writes (e.g., creating an expense, updating an expense's total amount) must be wrapped in `django.db.transaction.atomic()` blocks. This guarantees that if one part of the operation fails, the entire transaction rolls back, preventing orphaned records and corrupted ledgers.

### 23.3 Performance: Caching Strategy
While balances are computed on demand (DEC-01), the results must be temporarily cached (e.g., via Redis) for at least 60 seconds to prevent `O(N)` scaling collapse. The cache must be strictly invalidated whenever a related expense or settlement is created, updated, or deleted.

### 23.4 Observability: Logging and Monitoring
The application must use structured JSON logging (`structlog`) to record key events (e.g., `activity_logged`, `expense_created`). These structured logs will be shipped to a centralized observability platform (Datadog, ELK) to monitor system health and establish a clear audit trail for financial disputes.

---

*End of AI_CONTEXT.md — Version 1.1*
*This file must be updated every time a requirement, schema, or architecture decision changes.*
