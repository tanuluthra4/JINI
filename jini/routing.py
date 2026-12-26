"""Turn text into a Decision: either a tool call or a plain reply.

Two routers share that interface. Rules handle unambiguous commands locally
(no network, no cost). Everything else goes to the LLM with tool calling.
"""

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Decision:
    tool: str | None = None
    args: dict = field(default_factory=dict)
    reply: str = ""
    route: str = "rules"


# Patterns must match the whole sentence, so "explain how to start a startup"
# is not mistaken for a command.
RULES: list[tuple[str, str, dict]] = [
    (r"(?:open|launch|start) (?P<name>.+)", "open_target", {}),
    (r"play (?P<query>.+?)(?: on youtube)?", "play_youtube", {}),
    (r"(?:send )?(?:a )?(?:whatsapp )?message (?:to )?(?P<contact>\w+) "
     r"(?:saying|that) (?P<message>.+)", "send_message", {}),
    (r"video ?call (?P<contact>\w+)", "call", {"kind": "video"}),
    (r"call (?P<contact>\w+)", "call", {"kind": "voice"}),
]
WAKE_WORDS = r"^(?:(?:hey|hi|ok|okay) )?(?:jini[,]? )?(?:(?:can|could) you )?(?:please )?"


def match_rules(text: str, targets: set[str]) -> Decision | None:
    cleaned = " ".join(text.split()).rstrip(".!?")
    cleaned = re.sub(WAKE_WORDS, "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r" please$", "", cleaned, flags=re.IGNORECASE)
    for pattern, tool, fixed in RULES:
        match = re.fullmatch(pattern, cleaned, flags=re.IGNORECASE)
        if not match:
            continue
        args = {**match.groupdict(), **fixed}
        # Unknown open targets are left to the LLM ("open the site for my mail").
        if tool == "open_target" and args["name"].lower() not in targets:
            return None
        return Decision(tool, args)
    return None


SYSTEM_PROMPT = (
    "You are JINI, a desktop assistant. Call a tool only when the user asks for that "
    "action now. Questions about how to do something are answered in text. If a "
    "required detail is missing, ask for it. If the user names an app or site that "
    "is not listed, say it is not available; never open a different one. "
    "Never invent contacts or message text. "
    "Keep replies short, because they are read aloud."
)


class GeminiRouter:
    def __init__(self, api_key: str, model: str, tools: dict, client=None):
        from google import genai
        from google.genai import types

        self.client = client or genai.Client(api_key=api_key)
        self.model = model
        declarations = [
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description,
                parameters_json_schema={
                    "type": "object",
                    "properties": {
                        name: {"type": "string", "description": text}
                        for name, text in tool.params.items()
                    },
                    "required": list(tool.params),
                },
            )
            for tool in tools.values()
        ]
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[types.Tool(function_declarations=declarations)],
            # We run tools ourselves, after validation and confirmation.
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

    def route(self, text: str) -> Decision:
        response = self.client.models.generate_content(
            model=self.model, contents=text, config=self.config
        )
        if response.function_calls:
            # One action per request: extra calls are ignored on purpose.
            call = response.function_calls[0]
            return Decision(call.name, dict(call.args or {}), route="llm")
        return Decision(reply=(response.text or "").strip(), route="llm")
