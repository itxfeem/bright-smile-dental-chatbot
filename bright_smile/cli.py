"""Command-line demo: interactive chat or a scripted --demo run."""
from __future__ import annotations

import argparse
import sys

from .chatbot import DentalChatbot

DEMO_SCRIPT = [
    "Assalam-o-Alaikum",
    "root canal kitne ka hai?",
    "mujhe safai ki appointment chahiye",
    "1",            # first offered open day (Sundays are skipped)
    "1",            # first available slot
    "Ali Raza",
    "0300 1234567",
    "haan",
    "shukriya",
]


def run_demo(bot: DentalChatbot | None = None,
             out=sys.stdout) -> DentalChatbot:
    bot = bot or DentalChatbot()
    print("=== Bright Smile Dental Chatbot - scripted demo ===", file=out)
    for message in DEMO_SCRIPT:
        print(f"\nYou: {message}", file=out)
        print(f"Bot: {bot.handle(message)}", file=out)
    return bot


def run_interactive(bot: DentalChatbot | None = None,
                    inp=sys.stdin, out=sys.stdout) -> DentalChatbot:
    bot = bot or DentalChatbot()
    print("Bright Smile Dental Chatbot (type 'quit' to exit)", file=out)
    print("Bot: " + bot.handle("hello"), file=out)
    while True:
        try:
            line = inp.readline()
        except KeyboardInterrupt:
            break
        if not line:  # EOF
            break
        message = line.strip()
        if message.lower() in {"quit", "exit"}:
            print("Bot: Allah Hafiz!", file=out)
            break
        if message:
            print("Bot: " + bot.handle(message), file=out)
    return bot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bright-smile",
        description="Bilingual dental clinic booking chatbot (offline, "
                    "Python standard library only).")
    parser.add_argument("--demo", action="store_true",
                        help="run a scripted conversation and exit")
    parser.add_argument("--export-json", metavar="PATH",
                        help="export the front-desk lead inbox as JSON")
    parser.add_argument("--export-csv", metavar="PATH",
                        help="export the front-desk lead inbox as CSV")
    args = parser.parse_args(argv)

    bot = run_demo() if args.demo else run_interactive()
    if args.export_json:
        path = bot.inbox.export_json(args.export_json)
        print(f"\nLead inbox exported to {path} "
              f"({len(bot.inbox)} booking(s))")
    if args.export_csv:
        path = bot.inbox.export_csv(args.export_csv)
        print(f"Lead inbox exported to {path} "
              f"({len(bot.inbox)} booking(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
