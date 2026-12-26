"""Desktop window using Eel."""

import logging
from pathlib import Path

import eel

from .agent import Agent
from .speech import listen

log = logging.getLogger("jini")


def start(agent: Agent) -> None:
    eel.init(str(Path(__file__).parent / "web"))

    @eel.expose
    def ask(text: str) -> str:
        return agent.handle(text)

    @eel.expose
    def voice() -> dict:
        try:
            text = listen()
        except Exception:
            log.exception("microphone failed")
            return {"heard": None, "reply": "I couldn't use the microphone."}
        if not text:
            return {"heard": None, "reply": "I didn't catch that."}
        return {"heard": text, "reply": agent.handle(text)}

    eel.start("index.html", mode="edge", size=(1000, 700))
