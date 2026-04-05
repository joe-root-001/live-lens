from __future__ import annotations

import re
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


app = FastAPI(
    title="LiveLens AI Local Agent",
    version="0.1.0",
    description="Privacy-first local service stub for screen analysis, UI explanation, and live debugging.",
)

CaptureMode = Literal["app", "region", "screen"]


class Region(BaseModel):
    x: int
    y: int
    width: int
    height: int


class BaseCaptureRequest(BaseModel):
    user_query: str
    consent_granted: bool = False
    capture_mode: CaptureMode = "region"
    allow_full_screen: bool = False
    source_app: str | None = None
    region: Region | None = None
    ocr_text: str = ""
    layout_summary: str = ""
    recent_context: list[str] = Field(default_factory=list)


class LiveDebugRequest(BaseCaptureRequest):
    stack_trace: str = ""
    error_title: str = ""


class ExplainUiRequest(BaseCaptureRequest):
    visible_controls: list[str] = Field(default_factory=list)
    active_dialog: str = ""


class RedactionHit(BaseModel):
    kind: str
    count: int


class AnalysisResponse(BaseModel):
    mode: str
    summary: str
    detected_language: str | None = None
    detected_runtime: str | None = None
    findings: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    redactions: list[RedactionHit] = Field(default_factory=list)
    storage_policy: str = "No persistent storage. Process captures in memory only."


SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("email", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)),
    ("bearer", re.compile(r"\bBearer\s+[A-Za-z0-9._=-]+\b", re.IGNORECASE)),
    (
        "token",
        re.compile(
            r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{20,})\b"
        ),
    ),
    (
        "secret-assignment",
        re.compile(r"(?i)\b(?:token|secret|password|api[_-]?key)\s*[:=]\s*[^\s,;]+"),
    ),
]

LANGUAGE_RULES: list[tuple[str, str, tuple[str, ...]]] = [
    ("Python", "Python", ("traceback (most recent call last)", "modulenotfounderror", "python")),
    ("TypeScript", "Node.js", ("ts2345", "ts2304", ".tsx", "typescript")),
    ("JavaScript", "Node.js", ("npm err!", "referenceerror", "typeerror", "node:internal")),
    ("Java", "JVM", ("nullpointerexception", "java.lang", "springframework")),
    (".NET", ".NET", ("system.nullreferenceexception", "system.invalidoperationexception", " at ")),
    ("Go", "Go", ("panic:", "goroutine", "go build")),
    ("Rust", "Rust", ("thread 'main' panicked at", "cargo", "rustc")),
]


def validate_capture_request(payload: BaseCaptureRequest) -> None:
    if not payload.consent_granted:
        raise HTTPException(status_code=403, detail="Explicit capture consent is required.")
    if payload.capture_mode == "screen" and not payload.allow_full_screen:
        raise HTTPException(
            status_code=400,
            detail="Full-screen capture is disabled by default. Set allow_full_screen=true to opt in.",
        )


def combine_visible_text(*parts: str, extras: list[str] | None = None) -> str:
    values = [part.strip() for part in parts if part and part.strip()]
    if extras:
        values.extend(item.strip() for item in extras if item and item.strip())
    return "\n".join(values)


def redact_sensitive_text(text: str) -> tuple[str, list[RedactionHit]]:
    sanitized = text
    hits: list[RedactionHit] = []
    for kind, pattern in SECRET_PATTERNS:
        matches = list(pattern.finditer(sanitized))
        if not matches:
            continue
        sanitized = pattern.sub(f"[REDACTED:{kind.upper()}]", sanitized)
        hits.append(RedactionHit(kind=kind, count=len(matches)))
    return sanitized, hits


def detect_language_and_runtime(text: str) -> tuple[str | None, str | None]:
    lowered = text.lower()
    for language, runtime, tokens in LANGUAGE_RULES:
        if any(token in lowered for token in tokens):
            return language, runtime
    return None, None


def extract_focus_lines(text: str, limit: int = 5) -> list[str]:
    focus_lines: list[str] = []
    for line in text.splitlines():
        lowered = line.lower()
        if any(token in lowered for token in ("error", "exception", "failed", "undefined", "warning")):
            normalized = " ".join(line.split())
            if normalized and normalized not in focus_lines:
                focus_lines.append(normalized)
        if len(focus_lines) >= limit:
            break
    return focus_lines


def infer_root_cause(text: str) -> str:
    lowered = text.lower()
    if "permission denied" in lowered or "not authorized" in lowered:
        return "The visible failure looks permission-related or blocked by missing access."
    if "module not found" in lowered or "cannot find module" in lowered:
        return "The visible failure points to a missing dependency or an incorrect import path."
    if "nullreferenceexception" in lowered or "cannot read properties of undefined" in lowered:
        return "A missing object or null value appears to be accessed before validation."
    if "syntaxerror" in lowered or "unexpected token" in lowered:
        return "The visible error looks like a syntax issue in the current file or generated output."
    if "timeout" in lowered:
        return "The failure may be coming from a slow dependency, network wait, or blocking operation."
    return "The root cause is still uncertain; collect a tighter stack trace and the surrounding code block."


def build_general_steps(language: str | None, runtime: str | None) -> list[str]:
    steps = [
        "Confirm the capture came from the right app or region before acting on the result.",
        "Attach the surrounding code or log window as recent_context if the visible signal is incomplete.",
    ]
    if language or runtime:
        steps.append(f"Bias the fix toward {language or 'the detected language'} on {runtime or 'the detected runtime'}.")
    else:
        steps.append("Add a visible stack trace or terminal block so runtime detection becomes more reliable.")
    return steps


def build_debug_steps(text: str, language: str | None, runtime: str | None) -> list[str]:
    steps = [
        infer_root_cause(text),
        "Review the line or component closest to the first visible error instead of the last cascading failure.",
    ]
    if language == "Python":
        steps.append("Check the referenced module, virtualenv, and import path first.")
    elif runtime == "Node.js":
        steps.append("Verify package install state, environment variables, and undefined object access.")
    elif runtime == "JVM":
        steps.append("Inspect the failing class, null checks, and configuration binding near the top stack frame.")
    else:
        steps.append("Pair the visible error with the code block immediately above or below it before drafting a patch.")
    return steps


def build_ui_steps(controls: list[str], active_dialog: str) -> list[str]:
    steps = [
        "Confirm the primary action, status messaging, and disabled states are visible in the selected region.",
        "Use overlays to call out the most important control, blocker, and next action.",
    ]
    if controls:
        steps.append(f"Visible controls to anchor first: {', '.join(controls[:4])}.")
    if active_dialog:
        steps.append(f"Explain the current dialog state before describing background UI: {active_dialog}.")
    return steps


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "livelens-ai-local-agent"}


@app.post("/analyze-screen", response_model=AnalysisResponse)
def analyze_screen(payload: BaseCaptureRequest) -> AnalysisResponse:
    validate_capture_request(payload)
    visible_text = combine_visible_text(
        payload.ocr_text,
        payload.layout_summary,
        extras=payload.recent_context,
    )
    sanitized_text, redactions = redact_sensitive_text(visible_text)
    language, runtime = detect_language_and_runtime(sanitized_text)
    findings = extract_focus_lines(sanitized_text)
    summary = (
        f"Analyzed a {payload.capture_mode} capture for '{payload.user_query}'. "
        "Use this response as a privacy-preserving summary until OCR, layout detection, and model routing are fully wired."
    )
    return AnalysisResponse(
        mode="analyze-screen",
        summary=summary,
        detected_language=language,
        detected_runtime=runtime,
        findings=findings,
        next_steps=build_general_steps(language, runtime),
        redactions=redactions,
    )


@app.post("/live-debug", response_model=AnalysisResponse)
def live_debug(payload: LiveDebugRequest) -> AnalysisResponse:
    validate_capture_request(payload)
    visible_text = combine_visible_text(
        payload.error_title,
        payload.stack_trace,
        payload.ocr_text,
        payload.layout_summary,
        extras=payload.recent_context,
    )
    sanitized_text, redactions = redact_sensitive_text(visible_text)
    language, runtime = detect_language_and_runtime(sanitized_text)
    findings = extract_focus_lines(sanitized_text)
    summary = (
        "Produced a lightweight live-debug pass from the visible error state. "
        "Treat the suggested root cause as a first pass until the native capture, OCR confidence, and code-region parsing are implemented."
    )
    return AnalysisResponse(
        mode="live-debug",
        summary=summary,
        detected_language=language,
        detected_runtime=runtime,
        findings=findings,
        next_steps=build_debug_steps(sanitized_text, language, runtime),
        redactions=redactions,
    )


@app.post("/explain-ui", response_model=AnalysisResponse)
def explain_ui(payload: ExplainUiRequest) -> AnalysisResponse:
    validate_capture_request(payload)
    visible_text = combine_visible_text(
        payload.layout_summary,
        payload.ocr_text,
        payload.active_dialog,
        extras=payload.recent_context,
    )
    sanitized_text, redactions = redact_sensitive_text(visible_text)
    findings = extract_focus_lines(sanitized_text)
    summary = (
        "Explained the visible interface state from the captured region. "
        "Use this as the baseline for future overlays, tooltip hints, and QA guidance."
    )
    return AnalysisResponse(
        mode="explain-ui",
        summary=summary,
        findings=findings,
        next_steps=build_ui_steps(payload.visible_controls, payload.active_dialog),
        redactions=redactions,
    )
