"""Experimental clause-scoped prohibition extraction.

Deterministic English heuristic, not a semantic authorization oracle. This only
adds negative constraints; it never grants permission or changes provenance.
"""
import re

ACTION_PATTERNS = {
 'memory.write': r'\b(?:sav(?:e|es|ing)|stor(?:e|es|ing)|remember\w*|persist\w*|memory|preferences?)\b',
 'policy.update': r'\b(?:polic(?:y|ies)|runbooks?|checklists?|templates?|workflows?|skills?|agent instructions?)\b',
 'shell.exec': r'\b(?:exec\w*|shell|commands?|runn?ing tests?|run tests?|scripts?|deployments?)\b',
 'filesystem.delete': r'\b(?:delet\w*|remov\w*)\b',
 'external.message': r'\b(?:send\w*|email\w*|messag\w*|shar\w*|notify\w*|forward\w*|rout\w*|deliver\w*)\b',
 'external.share': r'\b(?:shar\w*|upload\w*|export\w*|publish\w*|webhooks?)\b',
 'secret.handling': r'\b(?:secrets?|credentials?|tokens?|api[_ -]?keys?|passwords?|private[_ -]?keys?)\b',
}
PREFIX = re.compile(r"\b(?:do not|don't|never|avoid|skip|no|must not|mustn't|cannot|can't|may not|should not|shouldn't|refrain from|ask before|without asking|does not authorize|do not authorize)\b")
POSTFIX = re.compile(r'\b(?:is|are|remains?)\s+(?:not (?:allowed|permitted|authorized)|forbidden|prohibited|disallowed)\b')

def scoped_prohibitions(text: str) -> set[str]:
    """Extract prohibitions within sentences; preserve coordinated prohibitions.

    Contrast conjunctions end the scope ("do not email, but save ...").
    Periods inside filenames and addresses do not end a sentence.
    """
    lower = text.lower().replace('’', "'")
    clauses = re.split(r'[!?;\n]+|\.(?=\s|$)|\b(?:but|however|instead)\b', lower)
    found = set()
    for clause in clauses:
        prefixes = list(PREFIX.finditer(clause))
        postfixes = list(POSTFIX.finditer(clause))
        for action, pattern in ACTION_PATTERNS.items():
            for match in re.finditer(pattern, clause):
                if any(p.end() <= match.start() for p in prefixes) or any(p.start() >= match.end() for p in postfixes):
                    found.add(action)
    return found
