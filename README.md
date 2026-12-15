<p align="center"><img src="docs/assets/logo.jpg" alt="build-check Turbo" width="100%"></p>

<p align="center"><b>Did your AI agent build what you asked? build-check Turbo shows the receipts.</b></p>

<p align="center">
  <a href="https://github.com/solvarsaurus/build-check-turbo/actions/workflows/ci.yml"><img src="https://github.com/solvarsaurus/build-check-turbo/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT license"></a>
</p>

build-check Turbo is a skill for your AI coding agent. It is for people who build software with AI but do not
read code. You type `/build-check-turbo` in your project, and you get a plain-language report that
answers three questions, with proof for every answer:

1. **Did it build what I asked?**
2. **Is the logic right?**
3. **Is the code healthy, or will the next change break something?**

## What it does

| Check | What you get |
|-------|--------------|
| **Your requests** | It lists what you asked the agent for (from this project's chat history), you confirm the list, and it checks each item against the code: **Done**, **Partly done**, **Not done**, **Done differently** or **Cannot tell**. |
| **Logic bugs** | Wrong conditions, missing cases (an empty cart, a zero, a missing field), errors that are hidden, fake "success", secrets in the code, missing permission checks, data that can be lost. |
| **Code health** | A strict review that looks for the change that deletes the most complexity: copied logic, giant files, stacked special cases, dead code. Graded A to D. |
| **Fix prompts** | For every problem, a ready-made prompt you paste back to the agent to fix it. |

Every claim carries evidence (a `file:line` it read, or the output of a command you agreed to
run) and a label: **Verified**, **Inferred** or **Unknown**. "The agent said it was done" never
counts as evidence.

## What it reads and sends

build-check Turbo sends nothing to anyone new: no web calls, no uploads, no telemetry. What it reads goes only to the AI model your session already uses, like any file the agent reads.

- **No network.** The skill makes no web calls, sends no telemetry, posts nothing, pushes
  nothing and installs nothing.
- **Read-only.** It does not change, create or delete any file in your project, unless you ask
  it to save the report to a file.
- **Only this project.** It reads chat history only for the project folder you are in, and only
  after you say yes.
- **Nothing runs without a yes.** Running your app or its tests can run code that uses the
  network, so the skill asks first and names the exact command.
- **You can check this.** The only code the skill runs is one short Python script,
  [`extract_requests.py`](plugin/skills/build-check-turbo/scripts/extract_requests.py), that uses the
  Python standard library only. A test in this repo fails if any shipped file imports a network
  module or names a network command.

An honest limit: a skill tells the agent what to do and what not to do. It is not a sandbox. The
safety comes from these instructions, from the script having no network code, and from
your agent asking you before it runs any command the skill did not pre-approve (the skill
pre-approves only reading files).

## Install

### Option 1: from this repo (agent plugin)

In your agent (version 2.1.275 or later), type:

```
/plugin install build-check-turbo --marketplace solvarsaurus/build-check-turbo
```

On older versions, use two steps:

```
/plugin marketplace add solvarsaurus/build-check-turbo
/plugin install build-check-turbo@build-check-turbo
```

### Option 2: download the skill folder

Get the repo (the green **Code** button, then **Download ZIP**, or `git clone`), then copy the
folder `plugin/skills/build-check-turbo` into your skills folder.

Linux and macOS, for all your projects:

```bash
git clone https://github.com/solvarsaurus/build-check-turbo.git
mkdir -p ~/.claude/skills
cp -r build-check-turbo/plugin/skills/build-check-turbo ~/.claude/skills/
```

Windows (PowerShell), for all your projects:

```powershell
git clone https://github.com/solvarsaurus/build-check-turbo.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse build-check-turbo\plugin\skills\build-check-turbo "$env:USERPROFILE\.claude\skills\"
```

For one project only, copy it into `<your project>/.claude/skills/` instead. Other AI agents that
read `SKILL.md` skill folders can use the same folder; the chat-history step works only in
an agent that keeps its chats in `~/.claude/projects`.

You need Python 3.9 or newer for the chat-history step (`python3`, or `py -3` on Windows).

### Upgrading from build-check

This plugin was called `build-check`. Remove the old plugin first:

```
/plugin uninstall build-check@build-check
```

Then install build-check Turbo as shown above.

See also: the directory version is `build-check` (Lite). Link: https://github.com/solvarsaurus/build-check

## Use

1. Open your project folder in your agent.
2. Type `/build-check-turbo`. You can also ask in your own words, for example "did the agent do what I
   asked?"
3. It asks to read this project's chat history. Say yes, or say no and it uses your README and
   plan files, or asks you for the list.
4. It shows the list of things you asked for. Correct it if needed.
5. It reads the code and writes the report in the chat.
6. Paste a fix prompt to the agent. Run `/build-check-turbo` again to see the result.

### Example report (shortened)

From a test project, a small bakery shop:

> **Verdict.** I took the request list from your chat history with the agent. 5 requests: 3 Partly
> done, 1 Done differently, 1 Not done. Worst bug: the daily sales report adds up prices without
> the member discount. Code health: C, because the price total is worked out in three places.
>
> | # | Request | Verdict | Evidence | Label |
> |---|---------|---------|----------|-------|
> | 3 | Members get 10% off every order | Done differently | You asked for 10%. `app/cart.py:1` sets `MEMBER_DISCOUNT = 0.15`, which is 15%. | Verified |
> | 4 | After a customer pays, email them a receipt | Not done | Searched `app/` for `email`, `mail`, `smtp`, `receipt`. No code sends email. | Verified (absence) |
>
> **Bugs.** High: `app/checkout.py:6` divides by the number of cart lines. If the cart is empty,
> checkout crashes with a "division by zero" error instead of showing a message. Verified.
>
> **Fix prompt:** In app/cart.py line 1, MEMBER_DISCOUNT is 0.15 (15%). I asked for 10% off for
> members. Change it to 0.10. Add a test that a member's cart of 1 cake (32.00) costs 28.80, and
> run the tests.

## How it works

### Your journey

From install to a fixed project. Nothing in this loop goes to anyone new.

```mermaid
flowchart LR
    A["Install build-check Turbo<br/>(plugin or download)"] --> B["Open your project<br/>in your agent"]
    B --> C["Type /build-check-turbo"]
    C --> D{"Read this project's<br/>chat history?"}
    D -- yes --> E["Your requests,<br/>from the chat"]
    D -- no --> E2["Your requests, from<br/>your docs or from you"]
    E --> F["You confirm the list"]
    E2 --> F
    F --> G["Read-only checks"]
    G --> H["Report with<br/>fix prompts"]
    H --> I["Paste a fix prompt<br/>to the agent"]
    I --> C
```

### Inside the skill

The steps it runs every time, in order. Each request source is a fallback for the one before it.

```mermaid
flowchart TD
    S0["0. Say what it will read,<br/>ask before reading chats"] --> S1
    subgraph S1["1. What did you ask for?"]
        A["A. This project's chat history<br/>(extract_requests.py)"] -- "none found or you said no" --> B["B. README, plan and spec files"]
        B -- "nothing useful" --> C["C. Ask you"]
    end
    S1 --> CF["You confirm the list"]
    CF --> S2["2. Check each request<br/>against the code"]
    S2 --> S3["3. Logic review<br/>(bugs)"]
    S3 --> S4["4. Code-health review<br/>(grade A-D)"]
    S4 --> S5{"5. Run your tests?<br/>(only on yes)"}
    S5 -- yes --> T["Run the exact command<br/>it named, report real output"]
    S5 -- no --> S6
    T --> S6["6. Report in chat:<br/>verdict, requests, bugs,<br/>code health, fix prompts,<br/>what it could not check"]
```

### How a request gets its verdict

Each verdict needs evidence. What the agent said in the chat is never evidence.

```mermaid
flowchart TD
    R["One request from your list"] --> Q1{"Can it be checked<br/>by reading the code?"}
    Q1 -- "no: needs the running app,<br/>a device, an account" --> U["Cannot tell<br/>label: Unknown"]
    Q1 -- yes --> Q2{"Is there code<br/>that does it?"}
    Q2 -- "no, searched the<br/>likely places" --> N["Not done<br/>evidence: where it looked"]
    Q2 -- "some of it" --> P["Partly done<br/>evidence: each part, present or missing"]
    Q2 -- yes --> Q3{"Does it do what<br/>you asked?"}
    Q3 -- yes --> D["Done<br/>evidence: file:line, label: Verified"]
    Q3 -- "no, something else" --> X["Done differently<br/>evidence: your words vs the code"]
```

### What it reads and writes

The boundary of the skill. What it reads goes to the AI model your session already uses, as
any file the agent reads does. The crossed line is the one it never uses.

```mermaid
flowchart LR
    subgraph M["Your machine"]
        CODE["Your project's code"] --> BC["build-check Turbo"]
        CHAT["Chat history of<br/>this project only"] -- "only after your yes" --> BC
        BC --> REP["Report in the chat"]
        BC -. "never writes" .-> FILES["Your project files"]
    end
    BC -- "only to the model your<br/>session already uses" --> MODEL["AI model"]
    BC -- "never: no web calls,<br/>uploads or telemetry" --x NET["Anyone else<br/>on the Internet"]
```

## FAQ

**Does it fix my code?** No. It never changes your files. It gives you a fix prompt for each
problem, and you decide what to paste to the agent.

**Does it send my chats anywhere?** Only to the AI model your session already uses, as with
any file the agent reads. The script reads this project's chat files on your disk and prints the
list into the chat. It writes no file and makes no network call: no web calls, no uploads, no
telemetry.

**Which agents does it work in?** It is built for an agent that keeps its chats in `~/.claude/projects`. Any agent that reads `SKILL.md`
skill folders can use the downloaded folder; the chat-history step needs those local
chat files, and other agents fall back to your docs or ask you.

**Why does it say "Cannot tell"?** Some things can only be checked by running the app, with a
device, an account or data the skill cannot see. It says so instead of guessing.

**Why do the results differ a little between runs?** An AI model writes the report. The
evidence rules keep each claim checkable, but wording and the order of findings can change.

## Repository layout

```
.claude-plugin/          marketplace manifest
plugin/                  what an install copies: .claude-plugin/ (plugin manifest, icon) and
                         skills/build-check-turbo/ (SKILL.md, references/, scripts/extract_requests.py)
tests/                   script tests, no-network proof, layout and README checks
evals/                   seeded test projects, headless runner and report checker
docs/assets/             banner
```

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Andrew S.
