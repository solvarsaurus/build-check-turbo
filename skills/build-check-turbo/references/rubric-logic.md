# Logic review: does the code do the right thing?

Look for code that makes the app do the wrong thing for its user. Report only what you can
point to. A style opinion is not a bug.

## What to look for

| Kind | Examples |
|------|----------|
| Wrong condition | `>` where `>=` was meant; `and` where `or` was meant; a check that is always true |
| Off by one | loops that skip the first or last item; page 2 that repeats the last row of page 1 |
| Missing case | empty cart, empty list, zero, negative number, missing field, very long text, two users at once |
| Error swallowed | an error is caught and ignored, so the app looks fine while the work was not done |
| Fake success | sample or hard-coded data shown as if real; a fallback value reported as a real result; a button that says "saved" when nothing was saved |
| Secrets in code | passwords, API keys or tokens written into the code or committed config |
| Missing permission check | any user can see or change another user's data; admin pages with no login check |
| Injection | user text put straight into a database query, a shell command or a web page |
| Data loss | delete with no confirmation or undo; a save that overwrites other people's changes; data kept only in memory |
| Money and numbers | money stored as floating point; rounding done in several places; totals that do not add up |
| Obvious slow path | a database query inside a loop over every row; loading a whole table to show one item |

## How to report each bug

- **Severity:**
  - **Critical:** loses or leaks data or money, or lets the wrong person in.
  - **High:** a main feature gives wrong results.
  - **Medium:** wrong results in a less common case.
  - **Low:** a small wrong result that a person would notice and work around.
- **Where:** `file:line`.
- **What goes wrong for the user:** one plain sentence. Example: "If the cart is empty, checkout
  crashes instead of showing a message."
- **Label:** Verified (you read the code path end to end), Inferred (likely from the code you
  read, not traced in full) or Unknown.
- **Fix prompt:** see the report format.

Trace before you claim. Follow the value from where it comes in to where it is used. If you did
not trace it, the label is Inferred.
