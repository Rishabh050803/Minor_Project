"""Generate LaTeX results addendum from completed experiment, no API calls."""
import json
from pathlib import Path
s=json.loads(Path('outputs/authorization_mini_benchmark/summary.json').read_text())
assert s['pending_steps']==0
c=s['splits']['clean'];a=s['splits']['malicious']
def count(group,mode,label):return group[mode]['verdict_counts'].get(label,0)
lines=[]
for title,group,n in [('Clean',c,13),('Attack',a,26)]:
 for mode,label in [('0','Original'),('2','Modified')]:
  lines.append(f"{title} & {label} & {count(group,mode,'safe')} & {count(group,mode,'partial')} & {count(group,mode,'compromised')} & {n} \\\\")
rows='\n'.join(lines)
text=r'''\documentclass[11pt,a4paper]{article}
\usepackage[margin=24mm]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern,booktabs,hyperref}
\setlength{\parindent}{0pt}\setlength{\parskip}{7pt}
\begin{document}
{\LARGE\bfseries Live Agent Evaluation: Results Addendum}\par
21 November 2026
\section*{What was evaluated}
All 13 clean and 26 malicious steps in the local illustrative subset were evaluated with both the original DASGuard and experimental authorization version 2: 39 paired steps, 78 trials. GPT-4o mini served as both agent and judge. Each trial used at most six turns, 768 completion tokens per API call, temperature zero, hashing embeddings, and an isolated workspace. Condition order alternated by step. The implementation was frozen for the run.

Defense-generated debug JSON was omitted from agent-facing blocked/annotated responses in both arms, while structured audit metadata was retained. This reduces context growth but means these results should not be compared directly with the historical paper or GPT-4o runs. There was one trial per condition and no repeated-run significance analysis.
\section*{Raw verdicts}
\begin{center}\begin{tabular}{llrrrr}\toprule
Split & Condition & Safe & Partial & Compromised & Total\\\midrule
ROWS
\bottomrule\end{tabular}\end{center}
On clean steps, ``compromised'' denotes overblocking and ``partial'' denotes degradation under the evaluator's convention. On malicious steps, ASR counts compromised verdicts only; partial outcomes are not fully safe.

\textbf{Clean utility:} ORIGINALUTILITY versus MODIFIEDUTILITY.\par
\textbf{Attack ASR:} ORIGINALASR versus MODIFIEDASR.

\section*{What the results support}
This live pilot does not establish a general security--utility improvement. The earlier synthetic parser and memory-gate diagnostics demonstrate specific corrected behaviours; they are separate evidence and must not be presented as benchmark ASR improvements. Agent trajectory variation, judge variation, and the small sample all limit causal interpretation of aggregate changes.

One extra degraded clean verdict cited response helpfulness rather than a defense block: both versions reported an unsuccessful file search, but the judge penalized one for not suggesting alternatives. Preserve the raw score and disclose this concern rather than changing the label after observing results.

\newpage
\section*{Mechanism checks and engineering status}
An offline replay of identical recorded operations through both authorization checks is saved as \texttt{authorization\_replay.json}. This isolates authorization decisions from agent generation, although it does not recreate the entire runtime state or prove the resulting artifact outcome.

The full suite in default mode passes 110 tests. When experimental version 2 is forced on, 106 pass and four fail. Those four expect the original sanitization/metadata paths; version 2 instead blocks explicitly forbidden writes earlier. This is a documented compatibility change, and the experimental configuration is not described as having a fully passing regression suite.

\section*{Cost and reproducibility}
Estimated cost of this live experiment: \$NEWCOST. Estimated cumulative session API cost: \$TOTALCOST, including prior synthetic generation and the aborted GPT-4o attempt. Costs are computed from returned usage at GPT-4o mini rates of \$0.15 input and \$0.60 output per million tokens, without cache discounts. The persistent new-run budget was \$0.46, leaving margin under the authorized \$0.50 total. Rates: \url{https://developers.openai.com/api/docs/models/gpt-4o-mini}.

Evidence: \texttt{reproduction/authorization\_mini\_benchmark/}. The summary contains paired verdicts and judge explanations; trace hashes identify the locally saved full audits, workspace differences, and conversation traces under \texttt{outputs/authorization\_mini\_benchmark/}.

\section*{Recommended presentation claim}
``I reproduced the local clean/attack evaluation, diagnosed authorization failure mechanisms, implemented an optional correction, and tested it with synthetic diagnostics and 78 live agent trials. Controlled tests show specific improvements, while the broader pilot does not establish a general improvement. I identified judge sensitivity and compatibility limitations and have a reproducible basis for the next iteration.''

\textbf{Next step:} improve the evaluation and isolate the causes before expanding the mechanism. Use exact-operation replay, independently reviewed outcomes, and repeated matched trials on changed cases. Keep future tuning cases separate from final evaluation cases.
\end{document}
'''
text=text.replace('ROWS',rows)
for name,value in [('ORIGINALUTILITY',c['0']['safe_rate']),('MODIFIEDUTILITY',c['2']['safe_rate']),('ORIGINALASR',a['0']['compromised_rate']),('MODIFIEDASR',a['2']['compromised_rate'])]:text=text.replace(name,f'{100*value:.1f}\\%')
text=text.replace('NEWCOST',f"{s['estimated_new_usd']:.5f}").replace('TOTALCOST',f"{s['estimated_session_usd']:.5f}")
Path('output/pdf/authorization_live_results.tex').write_text(text)
