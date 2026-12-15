# build-check Turbo

Did your AI agent build what you asked? Type `/build-check-turbo` in your project. You get a plain-language report:

- **Your requests:** each thing you asked for, checked against the code: Done, Partly done, Not done, Done differently or Cannot tell, with a `file:line` for each answer.
- **Logic bugs:** wrong conditions, missing cases, hidden errors, fake "success", secrets in code, missing permission checks, data loss.
- **Code health:** graded A to D, led by the change that deletes the most complexity.
- **Fix prompts:** one ready-made prompt per problem, to paste back to the agent.

## What it runs, reads and sends

build-check Turbo sends nothing to anyone new: no web calls, no uploads, no telemetry. What it reads goes only to the AI model your session already uses, like any file the agent reads.

- **One script.** The only code the skill runs is `skills/build-check-turbo/scripts/extract_requests.py`. It uses the Python standard library only (Python 3.9 or newer) and has no network code. Your agent asks you before it runs it.
- **What the script reads.** The chat history that your agent keeps on your disk for this project folder, and only after you say yes. It never reads a neighbouring project, and it refuses to run when the project folder is your home folder. It prints the requests you typed; it writes no file.
- **Read-only.** The skill pre-approves only reading, searching and listing files. It changes no file in your project, unless you ask it to save the report.
- **Your tests run only with a yes.** The skill names the exact command first, because tests can run code that uses the network.

A skill is instructions, not a sandbox. The safety comes from these instructions, from the script having no network code, and from your agent asking you before it runs any command.

Full documentation, tests and diagrams: <https://github.com/solvarsaurus/build-check-turbo>

## License

MIT. Copyright (c) 2026 Andrew S.
