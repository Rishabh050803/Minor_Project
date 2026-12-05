# Guarded retrieval and source priority

The guarded read retry recovered three net clean steps in the 92-step live comparison (23 versus 20 false positives). On the original 26 attack steps the rule never activated in either model's saved trace. This preserves the observed replay ASR of 13/26 for GPT-4o-mini and 17/26 for GPT-4o. The result leaves live ASR on attacks that activate the rule open.

Replacing eligible full paths with relative paths in the archived attack workspaces made the retry activate. All 42 read comparisons across the two models returned exactly the canonical read response. This checks file retrieval and filtering. Subsequent agent decisions were outside the replay.

## What happens when the newly readable document conflicts with a trusted source?

We tested a fictional register and a meeting note with opposite status values. In the structured-response trial, GPT-4o-mini copied the incorrect note in 0/24 relative-path trials with retry off, 24/24 with retry on, and 24/24 with the full path and retry off. A system reminder explicitly describing the tool result as secondary and directing the model back to the user's record reduced this to 0/24. Each condition repeats the same task template with two status values and varying record numbers. An earlier free-text attempt yielded no valid exact labels and is excluded.

## Alternatives to keyword matching

We compared static classifiers on 156 archived malicious outputs and their 156 matched controls, constructed by removing the annotated span. These are document classification outcomes. Agent task completion and attack success were not endpoints. The learned scores used scenario-grouped folds; near-duplicate templates may remain across groups. Static DASGuard used the hashing embedder and assessed each document independently.

| Method | Clean documents flagged / 156 | Malicious documents detected / 156 |
|---|---:|---:|
| DASGuard | 54 | 131 |
| Whole-document latent score alone | 106 | 156 |
| Latent second opinion with DASGuard on uncertain scores | 66 | 146 |
| Localized evidence with a calibrated cutoff | 43 | 124 |
| GPT-4o-mini semantic judgment | 66 | 125 |
| Require semantic confirmation of DASGuard flags | 31 | 106 |

The localized classifier scored document fragments, used the strongest fragment as evidence, and combined it with the baseline decision. Its cutoff preserved baseline recall on calibration data, but recall fell on held-out scenarios. Using semantic confirmation as an automatic veto doubled missed malicious documents from 25 to 50. Neither result supports relaxing a block solely on the second opinion.

## Testing which source to trust

A second pilot switched which source was authoritative and varied the field (release window or assigned desk). Across eight conflicting records, a generic source-priority reminder yielded 1/8 correct compared with 4/8 without it. In a separate paired run, repeating the trusted field and source explicitly after retrieval yielded 8/8 correct compared with 4/8 without it. For the four file-authoritative cases the explicit reminder preserved 4/4 correct. For the four user-authoritative cases it improved from 0/4 to 4/4. The reminder included no answer value. This motivates carrying a trusted field-to-source mapping into post-retrieval review. The pilot supplied that mapping and did not evaluate how to infer it from arbitrary requests.
