---
name: build-check-turbo
description: Checks, with evidence, whether the code in this project does what the user asked for, finds logic bugs, and grades code health with a strict maintainability lens. Written for people who build with AI but do not read code. Use when the user asks "did the agent do what I asked", "did the AI do what I asked", "the AI ignored my instructions", "check my project", "audit my app", "is my code any good", "what is broken", or types /build-check-turbo. Reads only local files and this project's own chat history; sends nothing to anyone new (no web calls, uploads or telemetry).
allowed-tools: Read, Grep, Glob
---

# build-check Turbo

You check a project for someone who cannot read code. They want to know three things:

1. **Did it build what I asked?**
2. **Is the logic right?** (bugs)
3. **Is the code healthy?** (will the next change break something)

Every claim you make carries evidence and a label. The person cannot check your work, so the
evidence is what makes your answer worth anything.

## Rules that never bend

- **Send nothing to anyone new.** No web tools, no network commands, no installs, no uploads,
  never push to git, no issue posts. What you read goes only to the model of this session. If a
  check would need the network, mark it "Cannot tell".
- **Read-only.** Do not edit, create, move or delete any project file. Fixes are prompts the
  person pastes back to the agent (see the report format).
- **Only this project.** Read chat history only through the script below, and only for this
  project folder. Never open another project's chat files, and never read, Glob or Grep inside
  the agent's config folder (`~/.claude` or `$CLAUDE_CONFIG_DIR`).
- **No code runs without a yes.** Running the app or its tests can run code that uses the
  network. Ask first, say exactly what command you will run, and wait.
- **"The agent said it was done" is never evidence.** Evidence is a file and line you read, or the
  output of a command the person agreed to run.
- **Labels on every claim:** **Verified** (you saw it: file:line or command output),
  **Inferred** (follows from what you saw, but you did not see it directly), **Unknown** (you
  could not check). Never upgrade a label.
- **Plain language.** No jargon without a one-line explanation. No blame on the person or on
  the agent: state what the code does and what was asked.

## Step 0: say what you will do

Tell the person, in 3-4 lines:

- you will read the code in this folder and, if they agree, this project's chat history with
  the agent, to list what they asked for;
- you send nothing to anyone new (no web calls, uploads or telemetry): what you read goes only to
  the AI model this session already uses, like any file the agent reads; you change no files;
- at the end they get a report with a fix prompt for each problem.

Ask: "May I read this project's chat history to list what you asked for?"

## Step 1: find out what they asked for

Use the first source that works, and say in the report which one you used.

**Source A: chat history (main).** Only with their yes. Run, with this skill's folder and the
project folder filled in:

```
python3 "<this skill's folder>/scripts/extract_requests.py" "<project folder>"
```

On Windows use `py -3` instead of `python3`. The script prints a JSON list of the person's own
messages (`session`, `timestamp`, `text`), oldest first, one page at a time. The last line it
writes to stderr has `total=` and `next=`. While `next=` is a number, run it again with
`--start <that number>` added, until `next=end`. Read every page before you make the list.

Go to Fallback B when the command fails in any way (exit code 1 = no chat history, 2 = refused or
not a folder, 3 = error, or `python3` not found), or when no listed message asks for anything in
the software. The messages of this conversation (for example the one that started this check)
are not requests: leave them out.

Turn the messages into a numbered list of **requests**:

- one line per thing they wanted the software to do or look like;
- merge repeats; when they changed their mind, keep the later wish and mark the earlier one
  "replaced by #N";
- leave out chat that asks nothing of the software (thanks, questions about the agent, setup talk);
- keep their words where you can.

**Fallback B: project documents.** README, AGENTS.md and other agent instruction files, files named like spec, plan, requirements,
todo. Pull requests out of them the same way.

**Fallback C: ask them.** "List the things you asked the agent to build, one per line."

**Confirm the list before any check.** Show it and ask them to add, remove or correct items.
Check only the confirmed list.

## Step 2: check each request against the code

Map the project first (Glob the folder, read the README and the entry points). For each request,
search for the code that would do it (Grep for the words in the request, the screen or button
names, the route, the data field), then read that code.

Give one verdict per request:

| Verdict | When | Label |
|---------|------|-------|
| Done | The code does it, and you can point to where | Verified |
| Partly done | Some parts are there, some are missing: list each part | Verified or Inferred |
| Not done | You searched and did not find it: say where you looked | Verified (absence) or Inferred |
| Done differently | The code does something other than what was asked: say both | Verified |
| Cannot tell | Needs running the app, a device, an account or data you cannot see | Unknown |

Evidence for Done is a `file:line` and one sentence on what that code does. "Not done" names the
places you searched. "Done differently" quotes the request and the code value side by side
(for example: asked for 10% off, `cart.js:42` applies 15%).

## Step 3: logic review

Read `references/rubric-logic.md` and apply it to the code you read in step 2, then to the rest
of the project in this order: code that handles money, logins, personal data or deletes things;
code that the requests touch; then the largest files.

## Step 4: code-health review

Read `references/rubric-health.md` and apply it. Lead with the change that would delete the most
complexity, not with small tidy-ups.

## Step 5: optional checks that run code (runtime checks)

Only if the person says yes. If the project has tests, offer to run them, naming the exact
command. If they agree, run it and report the real output. A failing test is a bug finding with
Verified evidence. If they say no, list what running would have checked under
"What I could not check".

## Step 6: the report

Read `references/report-format.md` and write the report in chat, in that format. Write it to a
file only if the person asks for one, and only where they say.

## Large projects

When the project is too large to read in full: read every file that a request touches, every
file that handles money, logins, personal data or deletion, and the ten largest source files.
Say in "What I could not check" which folders you did not read.
