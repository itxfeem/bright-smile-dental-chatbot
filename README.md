# Bright Smile Dental Chatbot

[![License: MIT](https://img.shields.io/github/license/itxfeem/bright-smile-dental-chatbot)](LICENSE) [![Tests](https://img.shields.io/badge/tests-passing-brightgreen)](#) [![Release](https://img.shields.io/github/v/release/itxfeem/bright-smile-dental-chatbot)](https://github.com/itxfeem/bright-smile-dental-chatbot/releases)

A bilingual (**English / Roman Urdu**) clinic booking chatbot engine for
dental clinics in Pakistan. Patients can ask about treatments and prices,
book an appointment slot, cancel by reference, and get a reminder message —
while the front desk exports every booking as a lead inbox in JSON or CSV.

> **Honest labelling:** this is a **showcase / portfolio project** by
> [Faheem (@itxfeem)](https://github.com/itxfeem), a Lahore-based developer
> working on AI chatbots and WhatsApp automation for clinics. "Bright Smile
> Dental" is a sample clinic: the name, address, phone number and PKR prices
> are illustrative, and this code is not presented as a live deployment for a
> real client. It runs fully offline and sends no messages by itself — the
> reminder output is WhatsApp/SMS-ready text that a clinic can wire to a
> messaging provider (see Roadmap).

## Features

- **Bilingual conversation** — detects English vs Roman Urdu per message and
  replies in the same language, e.g. *"mujhe safai ki appointment chahiye"*,
  *"root canal kitne ka hai?"*, *"kal 3 baje"*.
- **Treatment catalogue with PKR price ranges** — checkup, cleaning/scaling,
  filling, root canal, extraction, crown, whitening, braces and implant
  consultations, kids dentistry; each with duration and Urdu/English aliases
  (*safai*, *bharai*, *daant nikalwana*…).
- **Slot booking that skips Sundays** — Monday–Saturday hourly slots
  (10 AM–8 PM, lunch break 1–2 PM); past slots today and already-booked slots
  are never offered, and double-booking the same slot is prevented.
- **Flexible date/time input** — menu numbers, `YYYY-MM-DD`, `DD/MM/YYYY`,
  `today`/`aaj`, `tomorrow`/`kal`, `parso`, weekday names in both languages
  (*pir*, *mangal*, *itwaar*…), and times like `3pm`, `15:00` or `3 baje`.
- **Name & Pakistani mobile validation** — accepts `0300 1234567`,
  `+92 300 1234567`, `0092…`, normalizes to `+923001234567`, and politely
  re-asks on landlines or malformed numbers instead of crashing.
- **Booking references** — readable, phone-friendly IDs like
  `BSD-20261228-0001`, used to cancel (`cancel BSD-20261228-0001`) or fetch a
  reminder (`reminder BSD-20261228-0001`).
- **FAQ intents** — prices, opening hours, insurance/receipts, location, and
  emergency guidance (triage advice to call the clinic or visit a hospital
  ER — never a diagnosis). FAQs can interrupt mid-booking without losing the
  half-finished appointment.
- **Reminder message generation** — bilingual, WhatsApp-ready plain text with
  treatment, date/time and reference.
- **Front-desk lead inbox export** — all bookings (including cancellations)
  export to JSON or CSV for Excel/Google Sheets follow-up.
- **Zero dependencies** — Python 3.10+ standard library only, no API keys,
  no network, deterministic and unit-tested (76 tests).

## Quick start

```bash
git clone https://github.com/itxfeem/bright-smile-dental-chatbot.git
cd bright-smile-dental-chatbot

python main.py --demo        # scripted Roman Urdu conversation
python main.py               # interactive chat (type 'quit' to exit)
python -m bright_smile --demo
```

Export the lead inbox after a session:

```bash
python main.py --demo --export-json leads.json --export-csv leads.csv
```

Run the tests:

```bash
python -m unittest discover -s tests -v
```

## Example conversation

From `python main.py --demo` (offered dates/slots depend on the day you run
it; Sundays are always skipped):

```text
You: Assalam-o-Alaikum
Bot: Assalam-o-Alaikum! Bright Smile Dental, Lahore mein khush amdeed. ...

You: root canal kitne ka hai?
Bot: Root Canal (Nas ka Ilaaj): PKR 12,000-25,000 (taqreeban 60 minute).
     Final price muainay ke baad confirm hota hai. ...

You: mujhe safai ki appointment chahiye
Bot: Bohat khoob, Daanton ki Safai (Scaling) (PKR 3,000-6,000).
     Konsa din theek rahega? (Itwaar ko clinic band hota hai)
     1. Thursday, 24 December 2026
     2. Friday, 25 December 2026
     3. Saturday, 26 December 2026

You: 1
Bot: ... ko ye waqt dastiyab hain:
     1. 5:00 PM
     2. 6:00 PM
     3. 7:00 PM

You: 1
Bot: Aap ka pura naam kya hai?

You: Ali Raza
Bot: Aap ka mobile number (misal: 0300 1234567)?

You: 0300 1234567
Bot: Meharbani karke confirm karein:
     - Treatment: Daanton ki Safai (Scaling) (PKR 3,000-6,000)
     - Waqt: Thursday, 24 December 2026 5:00 PM
     - Naam: Ali Raza
     - Mobile: +92 300 1234567
     Kya main ye booking confirm kar doon? (haan/nahi)

You: haan
Bot: Booking ho gayi! Aap ka reference BSD-20261224-0001 hai. ...
     (followed by a bilingual reminder preview)
```

English works the same way: `hello` → `book a cleaning` → pick a day and
time → name → mobile → `yes`.

## Use it as a library

```python
from bright_smile import DentalChatbot

bot = DentalChatbot()
print(bot.handle("mujhe safai ki appointment chahiye"))
print(bot.handle("1"))            # first open day
# ... continue the conversation ...
bot.inbox.export_csv("leads.csv") # front-desk follow-up
```

Customise the sample clinic in `bright_smile/config.py` (name, city, phone,
hours) and the catalogue/prices in `bright_smile/catalogue.py`.

## How it works

Intent + rule engine (no ML model, no external API) with an explicit
conversation state machine:
`idle → treatment → date → time → name → phone → confirm → booked`.

| Module | Responsibility |
| --- | --- |
| `bright_smile/chatbot.py` | Conversation state machine, bilingual replies |
| `bright_smile/intents.py` | English/Roman-Urdu keyword intent + language detection |
| `bright_smile/catalogue.py` | Treatments, PKR ranges, aliases |
| `bright_smile/slots.py` | Slot generation (Sundays closed), date/time parsing |
| `bright_smile/validation.py` | Name + Pakistani mobile validation, yes/no parsing |
| `bright_smile/booking.py` | Booking record + reference generation |
| `bright_smile/inbox.py` | Lead inbox store, JSON/CSV export |
| `bright_smile/reminders.py` | Bilingual reminder text generation |
| `bright_smile/faq.py` | Hours / insurance / emergency / location answers |
| `bright_smile/cli.py` | Interactive CLI and `--demo` script |

Design choices worth noting: price questions outrank booking intent
(*"safai kitne ki hai?"* is a price question, not a booking), keyword
matching uses word boundaries (so *"hi"* doesn't fire inside *"this"*), the
slot is re-checked at confirmation time in case another patient took it
mid-conversation, and cancelled references are never reused.

## Tech

- Python 3.10+ (developed/tested on 3.12), standard library only
- `unittest` test suite — see [TESTING.md](TESTING.md) for actual results
- No API keys, no network calls, no database required

## Roadmap

- WhatsApp Business API / Twilio adapter so reminders actually send, with
  patient opt-in
- Persistent storage (SQLite) and a small front-desk web dashboard
- Multiple dentists/chairs with per-dentist calendars and treatment-length
  aware slots
- Reschedule flow, waitlist for full days, and holiday calendar
- Optional LLM fallback for free-form questions, keeping booking rules
  deterministic
- Urdu script (اردو) support alongside Roman Urdu

## Author

Built by **Faheem** ([@itxfeem](https://github.com/itxfeem)), Lahore —
AI chatbots and WhatsApp automation for clinics and small businesses.

## License

[MIT](LICENSE) © Faheem
