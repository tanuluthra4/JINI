"""The agent: route, validate, confirm, execute, log."""

import logging
import time

from .config import Settings, load_settings
from .contacts import Contacts
from .routing import Decision, GeminiRouter, match_rules
from .tools import Tool, ToolError, build_tools

log = logging.getLogger("jini")

YES = {"yes", "y", "confirm", "do it", "go ahead"}
MAX_INPUT = 1000


class Agent:
    def __init__(self, tools: dict[str, Tool], targets: set[str], llm=None):
        self.tools = tools
        self.targets = targets
        self.llm = llm
        self.pending: tuple[Tool, dict] | None = None

    def handle(self, text: str) -> str:
        text = text.strip()[:MAX_INPUT]
        if not text:
            return "I didn't catch that."

        if self.pending:
            tool, args = self.pending
            self.pending = None
            if text.lower().rstrip(".!") in YES:
                return self._execute(tool, args)
            return "Cancelled."

        start = time.perf_counter()
        try:
            decision = self.decide(text)
        except Exception:
            log.exception("routing failed")
            return "The AI service is unavailable. Direct commands like 'open notepad' still work."
        log.info(
            "route=%s tool=%s latency_ms=%.0f",
            decision.route, decision.tool, (time.perf_counter() - start) * 1000,
        )

        if decision.tool is None:
            return decision.reply or "I'm not sure how to help with that."
        return self._dispatch(decision)

    def decide(self, text: str) -> Decision:
        decision = match_rules(text, self.targets)
        if decision:
            return decision
        if self.llm:
            return self.llm.route(text)
        return Decision(reply="Set GEMINI_API_KEY to enable AI answers.")

    def _dispatch(self, decision: Decision) -> str:
        # LLM output is untrusted: check the tool and its arguments.
        tool = self.tools.get(decision.tool)
        args = decision.args
        if (
            tool is None
            or set(args) != set(tool.params)
            or not all(isinstance(v, str) and v.strip() for v in args.values())
        ):
            log.warning("rejected call tool=%s", decision.tool)
            return "I couldn't work out a safe action for that. Please rephrase."
        question = tool.confirm
        # The model can pick the wrong target, so check before opening its choice.
        if tool.name == "open_target" and decision.route == "llm":
            question = "Did you want me to open {name}?"
        if question:
            self.pending = (tool, args)
            return question.format(**args) + " (yes/no)"
        return self._execute(tool, args)

    def _execute(self, tool: Tool, args: dict) -> str:
        try:
            return tool.run(**args)
        except ToolError as error:
            return str(error)
        except Exception:
            log.exception("tool failed: %s", tool.name)
            return "Something went wrong while doing that."


def create_agent(settings: Settings | None = None) -> Agent:
    settings = settings or load_settings()
    tools = build_tools(settings, Contacts(settings.db_path, settings.country_code))
    llm = GeminiRouter(settings.api_key, settings.model, tools) if settings.api_key else None
    return Agent(tools, set(settings.apps) | set(settings.sites), llm)
