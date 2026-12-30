# Setup

Fifteen minutes, no dependencies beyond Python 3.8+.

## 1. Put the folder somewhere

```bash
cp -r night-shift-kit ~/night-shift
cd ~/night-shift
```

## 2. Write your config

```bash
cp config.example.json config.json
```

Edit `config.json`:

| Key | What it means |
|---|---|
| `provider` | The name printed on the usage line, e.g. `CommandCode GOAT`, `Claude Max`, `OpenRouter`. |
| `ceiling_per_night` | The most one night may spend, in your currency. |
| `window` | The night's hours, printed in the prompt. |
| `gate.month_pct` / `week_pct` / `five_hour_pct` | The gate closes at or above these percentages. |
| `usage_cmd` / `usage_file` | Where the usage numbers come from. See step 3. |
| `on_missing_usage` | `open` (default, fail-open with a note) or `closed`. |

## 3. Feed it real usage numbers

The preflight wants one JSON object:

```json
{"month_used": 3.05, "month_cap": 70.0,
 "week_used": 3.05, "week_cap": 35.0,
 "five_hour_used": 0.29, "five_hour_cap": 14.0}
```

Two ways to supply it:

- **A file.** Point `usage_file` at a JSON file your own script refreshes (for example a cron job that calls your provider's billing API and writes `usage.json`). `usage.example.json` is a valid example.
- **A command.** Set `usage_cmd` to any shell command that prints that JSON on stdout. The preflight runs it with a 30 second timeout on every call. Keep your API key in the environment or a file only your user can read, never in `config.json`.

If neither works, the preflight still prints the block and says the numbers are unavailable, and the gate follows `on_missing_usage`.

## 4. Test the three scripts

```bash
python3 scripts/preflight.py                 # GATE: OPEN with the example usage
python3 scripts/new_night.py                 # creates nights/<today>/record.md
python3 scripts/verify.py nights/<today>     # FAIL until the record says check: pass
```

Try the closed gate: copy `usage.example.json` to `usage.json`, set `month_used` to 60 (86% of 70), run `preflight.py` again. It should print `GATE: CLOSED (month 86% >= 85%)`. Delete `usage.json` when you are done.

## 5. Schedule the night

Cron example (20:30 start, 07:00 watchdog). Replace `YOUR_AGENT` with your agent's one-shot CLI:

```cron
30 20 * * * cd $HOME/night-shift && { python3 scripts/preflight.py; echo; cat nightly-prompt.md; } | YOUR_AGENT
0 7 * * *   cd $HOME/night-shift && python3 scripts/watchdog.py --night-dir nights/$(date +\%F)
```

If your scheduler injects the prompt itself (Hermes, OpenClaw, a custom runner), run `preflight.py` as the script step and paste its stdout into the prompt, the way the example prompt shows.

Have your runner write its PID at start so the watchdog has something to stop:

```bash
mkdir -p nights/$(date +%F) && echo $$ > nights/$(date +%F)/run.pid
```

macOS launchd users: two `StartCalendarInterval` jobs pointing at the same commands work the same way.

## 6. Each night

1. The scheduler runs `preflight.py` and injects the block.
2. If the gate is closed, the agent replies `[SILENT]` and stops.
3. Otherwise the agent does the work, checks it three times, fills the record.
4. Run `python3 scripts/verify.py nights/<date>`. It must print `PASS` before the night counts.
5. Log any spend in `LEDGER.md` with a receipt path.

## Notes

- `verify.py` accepts `status: done` (needs an Artifact path that exists in the night folder) or `status: quiet` (no artifact needed, but the morning line must still say so).
- The gate is fail-open by default because a flaky billing API should not silently end your run. If you would rather fail closed, set `on_missing_usage` to `closed`.
- Nothing here phones home, and nothing stores credentials.
