# AI Usage Notes

I used Claude to help build this assignment. Below is a breakdown of what
came from the AI, what I changed or checked myself, and what I chose not
to use.

## 1. What was AI-generated vs. written by me

**AI-generated (starting point):**
- The overall FastAPI project skeleton: `src/main.py` with the
  `ExpenseCreate`/`Expense` Pydantic models, the `ExpenseStore` in-memory
  repository class, and the five core route handlers (create, list,
  get-by-id, delete, totals).
- The initial pytest test suite in `tests/test_expenses.py`, including the
  `client` fixture pattern for resetting the store between tests.
- The `search` bonus endpoint and its tests.
- The first draft of this README.

**Written / decided by me:**
- Set up and debugged the actual dev environment on my machine (Windows),
  which took more effort than the code itself. My first attempt mixed
  PowerShell and Git Bash syntax in the same session (`venv\Scripts\Activate.ps1`
  doesn't work in Git Bash; `source venv/bin/activate` doesn't work either
  since Windows venvs put the activation script under `venv/Scripts/`, not
  `venv/bin/`). I standardized on Git Bash and used
  `source venv/Scripts/activate` instead.
- Hit a `Fatal error in launcher` when running the bare `uvicorn` command —
  the console-script launcher was pointing at a stale `C:\Python312\python.exe`
  path from an old/different Python install on my system, not the one in
  my venv. I fixed this by making sure the venv was actually activated
  *before* `pip install -r requirements.txt` (my first install had run
  against my global Python 3.11 install instead of the venv, which is why
  the launcher was broken). Once dependencies installed properly inside
  the activated venv, the plain `uvicorn src.main:app --reload` command
  worked correctly.
- Verified the route ordering in `src/main.py` (`/expenses/total` and
  `/expenses/search` declared before `/expenses/{expense_id}`) by reading
  through FastAPI's routing behavior — confirmed this matters because
  Starlette matches routes in declaration order, so an int-typed path
  param route declared first would shadow the literal `/total` and
  `/search` paths.

## 2. What I validated, tested, or changed, and why

- Ran a genuinely clean-checkout test on my own machine (Windows 11, Git
  Bash, Python 3.11) rather than trusting that the code worked just
  because the AI wrote it: fresh `python -m venv venv`, activated it,
  `pip install -r requirements.txt` into an empty venv, then started the
  server and ran the test suite — exactly the sequence a reviewer would
  follow from the README.
- Manually started the server (`uvicorn src.main:app --reload`) and
  exercised real endpoints through `/docs` (Swagger UI): created an
  expense with `POST /expenses`, then filtered it back out with
  `GET /expenses?category=Food`, and confirmed both returned the expected
  status codes and JSON shape (`201` and `200` respectively, visible in my
  server log).
- Ran the full test suite (`pytest tests/ -v`) on that same clean venv —
  all 17 tests passed on Windows/Python 3.11, not just in whatever
  environment the AI used to generate/verify the code, which matters
  since the grading is explicitly "run exactly as written" on a fresh
  checkout.
- Checked the validation rules were plausible by reading through the
  `field_validator`s in `ExpenseCreate` (empty title/category rejected,
  amount must be > 0, `date` must parse as ISO) and cross-referenced them
  against the assignment's field list rather than assuming they were
  correct.

## 3. AI suggestions I decided not to use, and why

- The AI offered to add JSON-file persistence (writing expenses to disk
  on every change) as an alternative to pure in-memory storage. I kept
  it in-memory because the assignment says either is fine, it keeps the
  tests fast and fully isolated (no leftover file state between test
  runs), and it's simpler to reason about for a 4-hour scope.
- The README originally suggested using `python -m uvicorn` /
  `python -m pytest` everywhere as a defensive measure against broken
  console-script launchers. Once I'd actually fixed my venv activation
  issue, the plain `uvicorn` and `pytest` commands worked fine on my
  machine, so I kept both documented but lead with the simpler bare
  commands since that's what I confirmed working end-to-end.
