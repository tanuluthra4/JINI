"""Every action JINI can take. Nothing outside this registry can be executed."""

import os
import webbrowser
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import quote, quote_plus

from .config import Settings
from .contacts import Contacts


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    params: dict[str, str]  # name -> description; all are required strings
    run: Callable[..., str]
    confirm: str = ""  # if set, ask this before running


class ToolError(Exception):
    """A failure that is safe to show to the user."""


def open_url(url: str) -> None:
    """Open a web or app link without going through a shell."""
    if hasattr(os, "startfile"):
        os.startfile(url)
    else:
        webbrowser.open(url)


def launch_app(path: str) -> None:
    if not hasattr(os, "startfile"):
        raise ToolError("Opening apps is only supported on Windows.")
    os.startfile(path)


def play_on_youtube(query: str) -> None:
    try:
        import pywhatkit  # imported late: it checks the network on import

        pywhatkit.playonyt(query)
    except Exception:
        open_url(f"https://www.youtube.com/results?search_query={quote_plus(query)}")


def build_tools(settings: Settings, contacts: Contacts) -> dict[str, Tool]:
    def open_target(name: str) -> str:
        key = name.strip().lower()
        if key in settings.apps:
            launch_app(settings.apps[key])
        elif key in settings.sites:
            open_url(settings.sites[key])
        else:
            raise ToolError(f"'{name}' is not on the allowed list. Add it to targets.json.")
        return f"Opening {key}."

    def play_youtube(query: str) -> str:
        play_on_youtube(query)
        return f"Playing {query} on YouTube."

    def number_for(contact: str) -> str:
        phone = contacts.find(contact)
        if phone is None:
            raise ToolError(f"I don't have a single contact named '{contact}'.")
        return phone

    def send_message(contact: str, message: str) -> str:
        phone = number_for(contact).lstrip("+")
        open_url(f"whatsapp://send?phone={phone}&text={quote(message)}")
        return f"Draft to {contact} is ready in WhatsApp. Press send there."

    def call(contact: str, kind: str) -> str:
        if kind not in ("voice", "video"):
            raise ToolError("A call must be voice or video.")
        phone = number_for(contact).lstrip("+")
        action = "video" if kind == "video" else "call"
        open_url(f"whatsapp://{action}?phone={phone}")
        return f"Starting a {kind} call with {contact}."

    tools = [
        Tool(
            "open_target",
            "Open an allowed desktop app or website by name.",
            {"name": f"One of: {', '.join([*settings.apps, *settings.sites])}"},
            open_target,
        ),
        Tool(
            "play_youtube",
            "Play a song or video on YouTube.",
            {"query": "What to play"},
            play_youtube,
        ),
        Tool(
            "send_message",
            "Draft a WhatsApp message to a saved contact.",
            {"contact": "Contact name", "message": "Message text"},
            send_message,
            confirm="Draft this message to {contact}: \"{message}\"?",
        ),
        Tool(
            "call",
            "Start a WhatsApp call with a saved contact.",
            {"contact": "Contact name", "kind": "voice or video"},
            call,
            confirm="Start a {kind} call with {contact}?",
        ),
    ]
    return {tool.name: tool for tool in tools}
