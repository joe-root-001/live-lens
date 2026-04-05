---
name: "live-screen-context"
description: "Use when the user wants help understanding visible code, logs, browser UI, or error dialogs through LiveLens AI; require per-capture consent, prefer app or region capture, redact secrets, and route to analyze-screen, live-debug, or explain-ui."
---

# LiveLens AI

## Quick start

- Confirm the LiveLens local agent is running before relying on automatic capture.
- Require explicit consent for every capture request.
- Default to `app` or `region` capture. Treat `screen` capture as opt-in only.
- Redact emails, tokens, bearer credentials, and obvious secrets before reasoning.
- Do not persist raw captures unless the user explicitly enables it.

## When to use this skill

- The user asks "Why is this code failing?"
- The user wants a visible UI explained or reviewed.
- The user wants help from what is already on screen instead of pasting text manually.
- The user wants debugging help from logs, terminals, stack traces, or browser state.

## Routing guide

### General screen understanding

Use `POST /analyze-screen` when the user wants:

- A contextual explanation of what is visible
- A review of a PR, terminal output, or legacy code shown on screen
- A high-level summary of the current working state

### Debugging

Use `POST /live-debug` when the user says:

- "Fix this error"
- "Why is this code failing?"
- "What is wrong here?"

Expected behavior:

- Detect the language and runtime from visible code or logs.
- Pull the most relevant error and stack-trace lines.
- Explain the likely root cause.
- Suggest a patch-ready direction when confidence is high.

### UI explanation

Use `POST /explain-ui` when the user says:

- "Explain this UI"
- "Why is this screen broken?"
- "Walk me through this flow"

Expected behavior:

- Describe the page hierarchy and likely task flow.
- Point out visible blockers, disabled states, or suspicious affordances.
- Call out accessibility and usability concerns when relevant.

## Output rules

- Quote only the minimum visible evidence needed to support the answer.
- State uncertainty when OCR or layout parsing looks noisy.
- Prefer actionable next steps over vague advice.
- Never echo secrets that were redacted.

## Fallback

If the local agent or connector is not yet wired up, ask the user to start the local LiveLens service or provide a screenshot manually as a temporary fallback.
