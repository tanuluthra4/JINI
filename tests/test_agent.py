from types import SimpleNamespace

import pytest

from jini import tools as tool_module
from jini.agent import Agent
from jini.config import Settings
from jini.contacts import Contacts
from jini.routing import Decision, GeminiRouter, match_rules
from jini.tools import build_tools

TARGETS = {"notepad", "youtube"}


@pytest.fixture
def opened(monkeypatch):
    """Record actions instead of performing them."""
    calls = []
    monkeypatch.setattr(tool_module, "open_url", calls.append)
    monkeypatch.setattr(tool_module, "launch_app", calls.append)
    monkeypatch.setattr(tool_module, "play_on_youtube", calls.append)
    return calls


@pytest.fixture
def contacts(tmp_path):
    book = Contacts(str(tmp_path / "test.db"))
    book.add("Mom", "99999 99999")
    return book


def make_agent(contacts, llm=None):
    return Agent(build_tools(Settings(), contacts), TARGETS, llm)


def fake_llm(decision):
    return SimpleNamespace(route=lambda text: decision)


def test_open_allowed_app(opened, contacts):
    assert make_agent(contacts).handle("Jini, open notepad") == "Opening notepad."
    assert opened == ["notepad.exe"]


@pytest.mark.parametrize("name", ["x & echo injected", "C:\\evil.exe", "cmd /c del *"])
def test_unlisted_targets_never_run(opened, contacts, name):
    agent = make_agent(contacts, fake_llm(Decision("open_target", {"name": name})))
    assert "not on the allowed list" in agent.handle(f"open {name}")
    assert opened == []


@pytest.mark.parametrize("answer, runs", [("yes", True), ("no", False), ("maybe", False)])
def test_calls_need_confirmation(opened, contacts, answer, runs):
    agent = make_agent(contacts)
    assert "(yes/no)" in agent.handle("video call mom")
    assert opened == []
    agent.handle(answer)
    assert opened == (["whatsapp://video?phone=919999999999"] if runs else [])


def test_message_text_is_url_encoded(opened, contacts):
    agent = make_agent(contacts)
    agent.handle("message mom saying hi & bye")
    agent.handle("yes")
    assert opened == ["whatsapp://send?phone=919999999999&text=hi%20%26%20bye"]


def test_unknown_contact(opened, contacts):
    agent = make_agent(contacts)
    agent.handle("call mo")
    assert "don't have a single contact" in agent.handle("yes")
    assert opened == []


@pytest.mark.parametrize(
    "decision",
    [
        Decision("delete_files", {"path": "C:\\"}),
        Decision("open_target", {}),
        Decision("open_target", {"name": 5}),
        Decision("open_target", {"name": "notepad", "extra": "x"}),
    ],
)
def test_bad_llm_calls_are_rejected(opened, contacts, decision):
    reply = make_agent(contacts, fake_llm(decision)).handle("do something")
    assert "safe action" in reply
    assert opened == []


@pytest.mark.parametrize(
    "text", ["what is a brain teaser", "explain how to start a startup", "how do I call an API"]
)
def test_questions_are_not_commands(text):
    assert match_rules(text, TARGETS) is None


def test_llm_outage_is_handled(contacts):
    def fail(text):
        raise TimeoutError

    agent = make_agent(contacts, SimpleNamespace(route=fail))
    assert "unavailable" in agent.handle("what is recursion")


@pytest.mark.parametrize("function_calls", [True, False])
def test_gemini_response_parsing(contacts, function_calls):
    call = SimpleNamespace(name="play_youtube", args={"query": "lofi"})
    response = SimpleNamespace(function_calls=[call] if function_calls else None, text=" Hi ")
    client = SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kw: response))
    router = GeminiRouter("unused", "m", build_tools(Settings(), contacts), client=client)
    decision = router.route("something relaxing")
    if function_calls:
        assert (decision.tool, decision.args) == ("play_youtube", {"query": "lofi"})
    else:
        assert (decision.tool, decision.reply) == (None, "Hi")


def test_contacts_replace_and_validate(contacts):
    contacts.add("mom", "+44 7700 900000")
    assert contacts.find("MOM") == "+447700900000"
    with pytest.raises(ValueError):
        contacts.add("x", "12; drop table")


def test_open_whatsapp(opened, contacts):
    agent = Agent(build_tools(Settings(), contacts), {"whatsapp"})
    assert agent.handle("Open Whatsapp") == "Opening whatsapp."
    assert opened == ["whatsapp://"]


def test_model_chosen_target_is_confirmed(opened, contacts):
    guess = Decision("open_target", {"name": "youtube"}, route="llm")
    agent = make_agent(contacts, fake_llm(guess))
    assert "(yes/no)" in agent.handle("open spotify")
    assert opened == []
