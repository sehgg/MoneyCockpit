# Feature Implementation

Implement a new feature in MoneyCockpit using TDD.

## Steps

### 1. Read Documentation

- Find the matching spec in `docs/features/`
- Read all ADRs in `docs/decisions/`

### 2. Ask Clarifying Questions

Identify all ambiguities and ask them in a single message before proceeding.

### 3. Plan Tasks

Use `TaskCreate` to create individual, trackable tasks:
- Data model / schema changes
- Service layer logic
- API endpoints / routers
- Templates / frontend
- Tests

### 4. Write Tests First (Red)

Write tests before implementing. They must fail at this point.

### 5. Implement the Feature (Green)

Write the minimum code to make all tests pass. Run `pytest -v` to confirm.

### 6. Commit

1. `ruff check . --fix && ruff format .`
2. `pytest -v`
3. Manual smoke test if UI was changed
4. Commit following the git conventions (Make sure to commit the code changes and the test changes)
