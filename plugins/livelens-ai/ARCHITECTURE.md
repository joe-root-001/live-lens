# LiveLens AI Architecture

## Product goal

LiveLens AI turns visible screen state into actionable help for developers, QA, support, and learning workflows. The system is local-first and privacy-critical by design.

## Core components

### 1. Native capture agent

- Recommended stack: Tauri for the desktop shell and Rust for low-latency OS access.
- Responsibilities:
  - Request and track explicit user consent for each capture.
  - Capture app windows or selected screen regions.
  - Keep full-screen capture disabled by default.
  - Redact emails, tokens, and obvious secrets before upload or inference.
  - Stream compressed frame snapshots to the reasoning layer.

### 2. Reasoning service

- Current scaffold: `scripts/local_agent_service.py`
- Recommended evolution:
  - OCR via Tesseract or PaddleOCR.
  - Layout detection for panes, dialogs, terminals, buttons, and code regions.
  - Language/runtime detection from logs and visible code.
  - Prompt assembly that combines the current frame, recent context, and the user query.

### 3. Codex plugin layer

- Manifest: `.codex-plugin/plugin.json`
- Skill: `skills/live-screen-context/SKILL.md`
- Future work:
  - Wire `.mcp.json` to a local MCP bridge.
  - Register the desktop app in `.app.json` once a connector exists.
  - Add hooks only for safe, deterministic automations.

## Request flow

1. User says something like "Fix this error" or "Explain this UI".
2. LiveLens asks for capture consent.
3. The capture agent grabs an app window or region.
4. Redaction runs before reasoning.
5. OCR and layout parsing extract structured context.
6. The context builder merges current frame data, recent frames, and the user prompt.
7. The routing layer chooses `/analyze-screen`, `/live-debug`, or `/explain-ui`.
8. The response returns findings, evidence, suggested fixes, and future overlay anchors.

## Endpoint contracts

### `POST /analyze-screen`

Use for general understanding when the user wants a contextual explanation of visible code, logs, or a UI state.

Suggested request fields:

- `user_query`
- `consent_granted`
- `capture_mode`
- `source_app`
- `region`
- `ocr_text`
- `layout_summary`
- `recent_context`

Returns:

- Redaction summary
- Detected language/runtime when possible
- Focus findings
- Next-step suggestions

### `POST /live-debug`

Use when the user asks for root cause analysis or a fix suggestion.

Suggested request additions:

- `stack_trace`
- `error_title`

Returns:

- Detected runtime and likely failure class
- High-signal log or stack-trace lines
- Patch-oriented next steps

### `POST /explain-ui`

Use when the user asks for interface understanding, onboarding, or QA help.

Suggested request additions:

- `layout_summary`
- `visible_controls`
- `active_dialog`

Returns:

- Interface summary
- Primary callouts for hierarchy and flow
- Usability or accessibility observations

## Privacy and security rules

- Never capture without explicit consent for that request.
- Default to app or region capture.
- Keep full-screen capture opt-in only.
- Avoid disk writes unless the user explicitly enables persistence.
- Redact known secret patterns before model invocation.
- Surface uncertainty when OCR confidence is low.

## MVP roadmap

### Phase 1

- Manual capture trigger
- OCR plus prompt assembly
- Chat-style explanation response

### Phase 2

- Region selection
- Better code block detection
- Runtime-aware debug guidance

### Phase 3

- Streaming frame updates
- On-screen overlay hints
- Voice command entry points
