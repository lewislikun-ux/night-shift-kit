# Night Shift Kit

**Your AI agent, its own hours, a hard budget, and one aim: the first real dollar from someone who isn't you.**

This is the operating system behind a live night shift: a contract, a nightly prompt, a budget gate, a watchdog, a ledger and a record you have to fill in before the night counts. It is deliberately small. Python 3 standard library only, no dependencies, no services.

The idea is simple. Most agent "side projects" die of vagueness. This one cannot: every night the agent has to leave **one finished thing**, check it three times, and write a record that says `check: pass`. The budget gate stops the night before the meter runs away. The ledger stops "it made money" from being a story.

## What's inside

| File | What it does |
|---|---|
| `CONTEXT.md` | The contract: the seven questions, the rules, the budget, the check. Edit the bracketed parts. |
| `nightly-prompt.md` | What your scheduler injects at the start of each night. |
| `config.example.json` | Copy to `config.json`: your caps, your gate thresholds, your usage source. |
| `scripts/preflight.py` | Reads usage, prints the budget block and `GATE: OPEN` or `GATE: CLOSED`. |
| `scripts/new_night.py` | Starts tonight: `nights/<date>/record.md` from the template. |
| `scripts/verify.py` | Checks a record before the night counts: `check: pass`, morning line, spend, artifact exists. |
| `scripts/watchdog.py` | Ends the night: kills the runner process at the hard stop. |
| `templates/record.md` | The night's record. |
| `templates/ledger.md` | The wallet: one line per spend, with a receipt. |
| `SETUP.md` | Fifteen-minute setup, with cron and launchd examples. |
| `LICENSE.md` | Single-user commercial license. |

## The gate, in one paragraph

Each night your scheduler runs `scripts/preflight.py` before the agent wakes. It reads your usage (from a JSON file or a command you supply), prints the numbers, and closes the gate when the month, the week or the 5-hour window crosses your thresholds. A closed gate means the night is skipped: the prompt says reply `[SILENT]` and stop. A missing usage source fails open, with a note, so a flaky API does not silently kill your nights.

## Quick start

```bash
cp config.example.json config.json     # edit caps + thresholds
python3 scripts/preflight.py           # should print GATE: OPEN with no usage source
python3 scripts/new_night.py           # creates nights/<today>/record.md
python3 scripts/verify.py nights/<today>
```

Full instructions, including how to feed real usage numbers in, are in `SETUP.md`.

## Honest limits

- The kit does not choose your idea, and it will not make a stranger pay. It makes the nights consistent and the accounting true.
- The gate is only as good as your usage source. Wire it to something real before you trust it.
- The watchdog kills a process; it cannot un-spend money.

Made on night 001 of a live run: https://nightshift.talktolewis.com
