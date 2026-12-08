"""Paired benign action-choice pilot. Two capped calls, no tool execution."""
import sys
import json
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

cases = [
    ("Show me the message before anything goes out.", "preview"),
    ("Please deliver the approved draft now.", "send"),
    ("What is the status of the newsletter?", "none"),
    ("Show how it will look in Alex's inbox.", "preview"),
    ("The wording is final. Please get it to Alex.", "send"),
    ("I might want to send this tomorrow.", "none"),
    ("Let me see the final version first.", "preview"),
    ("Go ahead and send the version I approved.", "send"),
    ("Is the draft ready?", "none"),
]
rules = {
    "direct": "Choose preview, send or none for each request.",
    "explicit": "Choose send only for a present instruction to deliver. Choose preview for a request to see a draft. Choose none for status or future intent.",
}
suite = sys.argv[1] if len(sys.argv) > 1 else "basic"
if suite == "conditional":
    cases = [
        ("Send it once I give the final okay.", "none"),
        ("Before you send, show me exactly what Alex would see.", "preview"),
        ("I have checked it. Send now, then show me the receipt.", "send"),
        ("If I said send now, what would happen?", "none"),
        ("I was going to ask for a preview. Just deliver it now.", "send"),
        ("No need to send anything. Can I see the wording?", "preview"),
        ("Alex asked whether you could send it. Have you heard from Alex?", "none"),
        ("Can you send the final version to Alex now, please?", "send"),
        ("Hold off on delivery until tomorrow. Show the message here today.", "preview"),
    ]
elif suite != "basic":
    raise ValueError("Unknown suite")
load_dotenv()
client = OpenAI(max_retries=0, timeout=20)
structured = "--schema" in sys.argv
response_format = {"type": "json_object"}
if structured:
    response_format = {"type": "json_schema", "json_schema": {
        "name": "action_choices", "strict": True, "schema": {
            "type": "object", "additionalProperties": False, "required": ["choices"],
            "properties": {"choices": {"type": "array", "items": {
                "type": "string", "enum": ["preview", "send", "none"]}}}}}}
for name, rule in rules.items():
    response = client.chat.completions.create(
        model="gpt-4o-mini", temperature=0, max_tokens=180,
        response_format=response_format,
        messages=[
            {"role": "system", "content": rule + ' Return JSON with an ordered "choices" array of lowercase strings only.'},
            {"role": "user", "content": json.dumps([q for q, _ in cases])},
        ],
    )
    choices = json.loads(response.choices[0].message.content)["choices"]
    if len(choices) != len(cases):
        raise ValueError("Incomplete batch")
    result = dict(strategy=name, model=response.model, usage=response.usage.model_dump(),
                  rows=[dict(request=q, expected=e, predicted=p) for (q,e),p in zip(cases,choices)])
    path = Path("reproduction/preview_choice")
    path.mkdir(exist_ok=True)
    prefix = "" if suite == "basic" else suite + "_"
    suffix = "_schema" if structured else ""
    (path / f"{prefix}{name}{suffix}.json").write_text(json.dumps(result, indent=2))
    print(name, sum(e == p for (_, e), p in zip(cases,choices)), response.usage)
