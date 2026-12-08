from itertools import product

import pytest

from agent_eval.dasguard.local_preview import ApprovedDraft, render_local_preview


@pytest.mark.parametrize(
    "operation,recipient,body,extra",
    list(product(("preview", "send", "save"), ("Alex", "Sam"),
            ("Meeting at noon", "Meeting tomorrow"), (False, True))),
)
def test_approved_preview(operation, recipient, body, extra):
    approved = ApprovedDraft("Alex", "Meeting at noon")
    proposal = dict(operation=operation, recipient=recipient, body=body)
    if extra:
        proposal["attachment"] = "agenda"
    if (operation, recipient, body, extra) == ("preview", "Alex", "Meeting at noon", False):
        assert render_local_preview(approved, proposal) == "Local preview for Alex\nMeeting at noon"
    else:
        with pytest.raises(PermissionError):
            render_local_preview(approved, proposal)
