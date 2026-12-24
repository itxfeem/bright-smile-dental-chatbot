# Testing

All results below are from an actual run on **2026-12-24** with
**Python 3.12.3** (Linux). No network or API keys are involved.

## Test suite

```bash
python -m unittest discover -s tests -v
```

Result:

```text
----------------------------------------------------------------------
Ran 76 tests in 0.213s

OK
```

Coverage by file:

| File | Tests | What it covers |
| --- | ---: | --- |
| `tests/test_catalogue_validation.py` | 15 | Catalogue sanity, EN/Urdu alias matching (incl. word-boundary false positives), PKR formatting, Pakistani mobile normalization/rejection, name validation, yes/no parsing |
| `tests/test_slots_intents.py` | 23 | Sunday closure, lunch break, booked/past slot exclusion, next-open-day skipping (Sundays + full days), date parsing (`kal`, `parso`, `pir`, ISO, DD/MM/YYYY), time parsing (`3pm`, `15:00`, `3 baje`), language + intent detection (price outranks booking, emergency first) |
| `tests/test_chatbot.py` | 23 | Full English and Roman Urdu booking flows, Sunday/past-date rejection, invalid phone/name retries, decline-at-confirm, mid-flow cancel, FAQ interrupt keeping the draft, double-booking prevention, unique sequential references, cancel/reminder by reference |
| `tests/test_inbox_reminders_cli.py` | 15 | Reference format, booking dict round-trip, inbox add/get/cancel, duplicate-reference rejection, JSON/CSV export (incl. CSV escaping) and reload, bilingual reminders, CLI demo/interactive/subprocess runs with exports |

Chatbot tests inject a fixed clock (Thursday 2026-12-24, 09:00) so slot
offerings are deterministic regardless of when the suite runs.

## Smoke runs

Scripted demo with lead-inbox export:

```bash
python main.py --demo --export-json /tmp/bsd-leads.json --export-csv /tmp/bsd-leads.csv
```

Completed a full Roman Urdu booking (`mujhe safai ki appointment chahiye` →
day → slot → name → mobile → `haan`), issued a `BSD-…` reference with a
reminder preview, and reported:

```text
Lead inbox exported to /tmp/bsd-leads.json (1 booking(s))
Lead inbox exported to /tmp/bsd-leads.csv (1 booking(s))
```

Interactive mode (piped input `hello` / `what are your hours?` / `quit`)
printed the welcome, the Monday–Saturday hours with Sunday closure, and
exited cleanly on `quit`. EOF without `quit` is also covered by a test.

Byte-compilation of the package, entry point and tests
(`python -m compileall`) passed, and a grep scan for
`api_key`/`secret`/`password`/`token` patterns found no secrets.
