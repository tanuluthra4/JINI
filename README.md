# JINI

A voice and text desktop agent for Windows that turns a request into a **checked** action: open an app or site, play something on YouTube, or message and call a contact on WhatsApp.

The point of the project is letting an LLM choose actions without letting it do anything it likes.

## How it works

```text
voice or text
     |
  rule router ── exact command? ──────────┐   local, no API call
     | no                                  |
  Gemini tool calling ── text answer       |
     | tool call                           |
     └─────────────────────────────> validate ─> confirm ─> run
```

## Safety

- **Closed tool set.** Only the four functions in `jini/tools.py` can run.
- **Allowlisted targets.** Apps and sites must be listed in the defaults or `targets.json`.
- **No shell.** Commands are never built as shell strings.
- **Model output is untrusted.** Tool name and arguments are validated before use.
- **Confirmation** before messages and calls. Messages are drafted; you press send.
- **Exact contact match**, so a partial name can't reach the wrong person.

## Setup (Windows, Python 3.13)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # add your Gemini API key
python -m jini add-contact mom 9999999999
python -m jini              # window (needs Edge)
python -m jini --cli        # terminal
```

Without an API key, direct commands still work. To allow more apps and sites, copy `targets.example.json` to `targets.json`.

## Tests and evaluation

```powershell
pip install -r requirements-dev.txt
python -m pytest
python -m evals.run           # rules only
python -m evals.run --llm     # rules plus Gemini
```

`evals/cases.jsonl` holds 30 requests, including questions that look like commands and unsafe instructions. The runner reports correct routing, actions triggered when none was wanted, and latency. It never executes a tool.

| Mode | Correct | Unwanted actions |
|---|---|---|
| Rules only | 23/30 | 0 |
| Rules + Gemini | not yet measured | not yet measured |

The cases were written alongside the rules, so treat this as a regression check, not a measure of how well it generalises.

## Limitations

- Windows only for opening apps.
- Speech recognition uses Google's web service, so it needs internet.
- Each request stands alone: there is no conversation memory.
- One action per request.
- Push-to-talk only; no wake word.

## Project background

B.Tech Capstone Project, Department of Computer Engineering, J.C. Bose University of Science & Technology, YMCA, Faridabad.

**Author:** Tanu Luthra
