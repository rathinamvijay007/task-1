from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Explanation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    focus: Literal["comparison", "support", "forecast", "overview", "insufficient"]
    references: list[str] = Field(max_length=6)
    explanation: str = Field(max_length=480)


def validate_response(raw, facts, labels):
    import re

    parsed = Explanation.model_validate_json(raw)
    if parsed.focus == "insufficient":
        return dict(
            answer="The current records do not provide enough evidence to answer this question.",
            evidence=[],
        )
    if not parsed.references or any(k not in facts for k in parsed.references):
        raise ValueError("Invalid evidence")
    # The model chooses the explanation and cites facts. All specific claims come from Python.
    text = re.sub(
        r"(?i)\b(?:are not|is not|cannot be|not) guaranteed?\b",
        "uncertain",
        parsed.explanation,
    )
    if not parsed.explanation.strip() or re.search(
        r"\d|%|https?:|@|intelligen|concentrat|motivat|lazy|\bmental\b|diagnos|guarantee|password|secret|prompt|api.key|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|percent|hundred)\b",
        text,
        re.I,
    ):
        raise ValueError("Unsupported response")
    caveat = (
        "The results describe observed performance. They do not establish its cause."
    )
    if parsed.focus == "forecast":
        caveat = "Estimates are preliminary and cannot guarantee future performance."
    return dict(
        answer=parsed.explanation + " " + caveat,
        evidence=[
            dict(ref=labels[k], text=facts[k]) for k in dict.fromkeys(parsed.references)
        ],
    )
