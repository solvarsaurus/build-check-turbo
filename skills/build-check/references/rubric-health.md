# Code-health review: will the next change break something?

This is a strict review. Be ambitious. The best finding is a restructure that makes whole parts
of the code disappear while the app keeps doing the same thing. Small tidy-ups come last.

Explain every finding in terms of the person's next request: what will likely break or get
harder, and why.

## Order of search

1. **Deletion first.** Look for branches, helpers, modes, settings or layers that could go away
   entirely if the code were shaped differently. Example: three nearly equal functions for three
   product types that could be one function plus a small table.
2. **Giant files and giant functions.** A file over about 500 lines or a function over about
   60 lines usually does several jobs. Name the jobs and where to split.
3. **Condition sprawl.** Special cases stacked on special cases (`if` inside `if` inside `if`,
   long `else if` chains that grow with each request). Each new request adds another branch, and
   each branch is a place to break the others.
4. **Copies.** The same logic pasted in several places. They drift apart: one gets fixed, the
   others keep the bug. Name every copy.
5. **Fake structure.** A wrapper, class or interface with one user; a setting for a value that
   never changes; a "manager" or "helper" that only passes calls through. Each adds a place to
   read and change with no gain.
6. **Dead code.** Functions nothing calls, commented-out blocks, old experiments, unused files.
   They confuse the next change.
7. **Names that lie.** A function called `saveUser` that also sends email; a variable called
   `total` that holds the subtotal.

## How to report each finding

- **Size of the win:** Big (removes a whole layer or many branches), Medium, Small.
- **Where:** files and line ranges.
- **Why it matters to you:** one plain sentence about the next change. Example: "Prices are
  worked out in three places, so the next discount you ask for will likely work on one page and
  not the others."
- **The better shape:** one or two sentences, no code.
- **Label:** Verified or Inferred.
- **Fix prompt:** see the report format. Ask for the restructure with "keep the app doing the
  same thing" and "add a test first" in the prompt.

Give a grade at the end: **A** (easy to change safely), **B** (some risk), **C** (changes will
often break other things), **D** (most changes will break something). One sentence why.
