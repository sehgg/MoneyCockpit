# Feature: Accounts

## Overview

Accounts represent the financial accounts a user wants to track (e.g. a current account, a credit card, a cash envelope). Every transaction is linked to exactly one account.

## Default Data

Three accounts are seeded automatically on first launch:

| Name | Description |
|---|---|
| Giro | Primary current account |
| Kreditkarte | Credit card |
| Haushalt | Household cash |

## Functionality

### Create
- The user enters a name and submits the inline form at the top of the accounts page.
- Account names must be unique (case-sensitive).
- Leading and trailing whitespace is stripped before saving.

### Read
- The accounts page lists all accounts sorted alphabetically (case-insensitive).
- Each row shows: name, number of linked transactions, creation date.

### Update
- Clicking the edit icon on a row replaces it with an inline edit form.
- The user can change the name and save or cancel.
- Duplicate names are rejected with an inline error message.

### Delete
- Clicking the delete icon shows a browser confirmation dialog.
- **Deletion is blocked** if the account still has linked transactions (`ON DELETE RESTRICT`). An inline error is shown instead of a silent failure.

## UI Behaviour (HTMX)

| Action | HTMX pattern |
|---|---|
| Open create form | `hx-get /accounts/new` → `#form-slot innerHTML` |
| Create account | `hx-post /accounts` → new `<tr>` prepended to table body; OOB swap clears form slot |
| Open edit row | `hx-get /accounts/{id}/edit` → row replaced with edit form (`outerHTML`) |
| Save edit | `hx-put /accounts/{id}` → row replaced with updated display row |
| Cancel edit | `hx-get /accounts/{id}/view` → row restored |
| Delete | `hx-delete /accounts/{id}` → row removed (`outerHTML` → empty) |

## Constraints

- Account name: non-empty, unique.
- An account cannot be deleted while it has transactions. The user must delete or reassign the transactions first.

## Related Files

| Type | Path |
|---|---|
| Model | `src/moneycockpit/models/account.py` |
| Service | `src/moneycockpit/services/accounts.py` |
| Router | `src/moneycockpit/routers/accounts.py` |
| Templates | `src/moneycockpit/templates/accounts/` |
| Tests | `tests/test_accounts.py` |
