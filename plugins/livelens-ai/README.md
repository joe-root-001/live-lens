# LiveLens AI

LiveLens AI is a repo-local Codex plugin scaffold for a privacy-first screen and context assistant. It is designed to help with visible-code debugging, UI explanation, and lightweight review workflows without copy-pasting screen content into chat.

## What this scaffold includes

- A valid Codex plugin manifest with LiveLens-specific metadata.
- A privacy-aware skill for screen-context analysis.
- A `hooks.json` placeholder so the manifest stays consistent as you add automation hooks.
- Empty `.mcp.json` and `.app.json` files that you can wire up later when the local agent and connector are ready.
- A FastAPI local-agent stub with `/analyze-screen`, `/live-debug`, and `/explain-ui` endpoints.
- Basic SVG assets so the plugin card has working icon/logo paths.

## Privacy defaults

- Explicit consent is required for every capture request.
- `region` or `app` capture is the default path.
- Full-screen capture stays blocked unless the caller explicitly opts in.
- OCR text is redacted in memory before analysis results are produced.
- Persistent storage is disabled by default.

## Folder layout

- `.codex-plugin/plugin.json`: plugin metadata and UI presentation.
- `skills/live-screen-context/SKILL.md`: guidance for privacy-aware screen analysis.
- `scripts/local_agent_service.py`: MVP REST service stub for the local agent.
- `ARCHITECTURE.md`: production-oriented design notes and endpoint contracts.
- `assets/`: starter icon and logo files referenced by the manifest.

## Running the local-agent stub

From the plugin root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn scripts.local_agent_service:app --app-dir . --reload --port 7421
```

Then open `http://127.0.0.1:7421/docs` for the interactive API docs.

## What is still intentionally blank

- `.mcp.json` is empty because there is not yet a real MCP bridge for the local agent.
- `.app.json` is empty because the desktop connector ID does not exist yet.
- Author, website, repository, and legal URLs in `plugin.json` are still TODOs for you to personalize.

## Recommended next steps

1. Build the native capture agent in Tauri so app-window capture and region capture are local-first.
2. Add OCR and layout parsing to the FastAPI stub, then route the cleaned context into your chosen model.
3. Replace the empty `.mcp.json` with a real local MCP bridge or plugin connector.
4. Add overlay rendering and voice control once the analysis loop is stable.
5. If you want the plugin to appear in Codex UI ordering, add a marketplace entry after deciding whether you want a repo-local or home-local install.
