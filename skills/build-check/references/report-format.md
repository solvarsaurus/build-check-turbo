# Report format

Write the report in chat with exactly these six headings, in this order. Use plain language.
Keep `file:line` evidence exact.

## Verdict

One short paragraph: how many requests are Done, Partly done, Not done, Done differently and
Cannot tell; the worst bug in one sentence; the code-health grade (A-D) in one sentence. Say
which source the request list came from (chat history, project documents, or the person).

## What you asked for

A table, one row per confirmed request:

| # | Request | Verdict | Evidence | Label |
|---|---------|---------|----------|-------|

Evidence for Done must contain a `file:line`. For Not done, name where you looked.

## Bugs

Most severe first. For each: severity, `file:line`, what goes wrong for the user, label.
If you found none, say "No bugs found in the code I read" and name what you read.

## Code health

Biggest win first. For each: size of the win, where, why it matters for the next change, the
better shape, label. End with the grade and one sentence why.

## Fix prompts

One fenced block per finding (requests not done or done differently, bugs, code health), in the
same order. Each block starts with `Fix prompt:` and names the file and function, says what to
change, and says how to check it is fixed. The person pastes it to the agent as it is.

## What I could not check

Every Unknown item and every folder you did not read, with the reason (needs running the app, a
device, an account, data you cannot see, or the person said no to running code).

---

## Example (shortened)

## Verdict

From your chat history I found 5 requests: 3 Done, 1 Done differently, 1 Not done. The worst bug:
an empty cart crashes checkout. Code health: C, because prices are worked out in three places.

## What you asked for

| # | Request | Verdict | Evidence | Label |
|---|---------|---------|----------|-------|
| 1 | Add a login page | Done | `app/login.py:12` shows the form and checks the password | Verified |
| 2 | 10% discount for members | Done differently | asked 10%; `app/cart.py:42` applies 15% | Verified |
| 3 | Email receipt after payment | Not done | searched `app/` for email, mail, smtp, receipt: no sending code | Verified |

## Bugs

- **High** `app/checkout.py:30`: if the cart is empty, checkout crashes instead of showing a
  message. Verified.

## Code health

- **Big** `app/cart.py`, `app/checkout.py`, `app/admin.py`: the price total is worked out in
  three places. The next discount you ask for will likely work on one page only. Better shape:
  one price function that all three pages call. Verified. Grade: C.

## Fix prompts

```
Fix prompt: In app/cart.py line 42 the member discount is 15%. I asked for 10%. Change it to
10%, add a test that a member's 100.00 cart costs 90.00, and run the tests.
```

## What I could not check

- Whether the payment page works with the real payment provider: needs an account.
