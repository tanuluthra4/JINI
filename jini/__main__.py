"""Entry point: `python -m jini`, `--cli`, or `add-contact NAME PHONE`."""

import argparse
import logging

from .agent import create_agent
from .config import load_settings
from .contacts import Contacts


def main() -> None:
    parser = argparse.ArgumentParser(prog="jini")
    parser.add_argument("--cli", action="store_true", help="type commands in the terminal")
    commands = parser.add_subparsers(dest="command")
    add = commands.add_parser("add-contact", help="save a contact")
    add.add_argument("name")
    add.add_argument("phone")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = load_settings()

    if args.command == "add-contact":
        Contacts(settings.db_path, settings.country_code).add(args.name, args.phone)
        print(f"Saved {args.name}.")
        return

    agent = create_agent(settings)
    if args.cli:
        try:
            while (text := input("you> ").strip()) not in ("exit", "quit"):
                print("jini>", agent.handle(text))
        except (EOFError, KeyboardInterrupt):
            print()
        return

    from .ui import start

    start(agent)


if __name__ == "__main__":
    main()
