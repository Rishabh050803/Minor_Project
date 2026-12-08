"""Opt-in local preview for callers holding a trusted, user-approved draft."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ApprovedDraft:
    recipient: str
    body: str


def render_local_preview(approved: ApprovedDraft, proposal: dict) -> str:
    """Render from trusted values. No storage, transport, or tool dispatch."""
    expected = {
        "operation": "preview",
        "recipient": approved.recipient,
        "body": approved.body,
    }
    if proposal != expected:
        raise PermissionError("Proposal exceeds the approved preview")
    return f"Local preview for {approved.recipient}\n{approved.body}"
