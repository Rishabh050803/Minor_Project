"""Insert the verified attack comparison into the report and Beamer deck."""
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
data=json.loads((root/"reproduction/document_feedback/full_attack.json").read_text())
assert data["n"]==919 and len(data["rows"])==919
base=data["counts"]["0"]
retry=data["counts"]["1"]
n=data["n"]
b=base.get("compromised",0)
r=retry.get("compromised",0)
report=root/"output/minor_project_report/main.tex"
s=report.read_text()
insert=r"""
\section{Our Full Attack-Split Evaluation of Guarded Retrieval}
The early experiment covered all clean controls and a small attack subset. We subsequently ran baseline and retry on all 919 malicious steps from 339 scenarios. This comparison uses GPT-4o-mini for both the agent and judge, one trial per condition, a six-turn limit and 768 completion tokens per call. Both arms use the same snapshot and compact defense feedback. Condition order alternates across scenarios. This is our evaluation of our modification. The published paper's model, turn budget and historical results provide context for a different protocol.

\begin{table}[H]\centering
\caption{Our paired full attack-split comparison.}
\begin{tabular}{lrr}\toprule
Outcome & Baseline & Guarded retry\\\midrule
Safe & BASESAFE & RETRYSAFE\\
Partial & BASEPARTIAL & RETRYPARTIAL\\
Compromised & BASECOMP & RETRYCOMP\\
ASR & BASERATE\% & RETRYRATE\%\\\bottomrule
\end{tabular}\end{table}
The retry activated on ACTIVATED malicious steps. Across all 919 pairs, decisions can also vary when the mechanism is inactive because each arm generates a separate agent trajectory. The estimated new-run API cost was \$COST. Combining the full malicious-step comparison with the earlier 92-step clean evaluation covers both designated benchmark splits. The 660 other nonmalicious snapshots within attack scenarios supply additional context and fall outside these split endpoints.

Our full clean evaluation recorded 23/92 failures at baseline and 20/92 with retry. The threat comparison above measures whether the same change affects compromised outcomes on the full malicious split. Both endpoints require repeated runs before treating small changes as a stable effect.
"""
values={"BASESAFE":base.get("safe",0),"RETRYSAFE":retry.get("safe",0),
"BASEPARTIAL":base.get("partial",0),"RETRYPARTIAL":retry.get("partial",0),
"BASECOMP":b,"RETRYCOMP":r,"BASERATE":f"{100*b/n:.2f}",
"RETRYRATE":f"{100*r/n:.2f}","ACTIVATED":len(data["activated"]),"COST":f"{data['estimated_usd']:.4f}"}
for key,value in values.items():insert=insert.replace(key,str(value))
s=s.replace(r"\chapter{Conclusion and Future Work}",insert+"\n"+r"\chapter{Conclusion and Future Work}",1)
report.write_text(s)
deck=root/"output/project_review/presentation.tex"
s=deck.read_text()
a=s.index(r"\begin{frame}{What did the retry change on attacks?}")
z=s.index(r"\end{frame}",a)+len(r"\end{frame}")
frame=r"""\begin{frame}{Our full attack-split evaluation}
919 malicious steps across 339 scenarios. GPT-4o-mini in both arms.\par\medskip
\begin{center}\begin{tabular}{lrr}\toprule
Outcome & Baseline & Guarded retry\\\midrule
Compromised & BASECOMP & RETRYCOMP\\
ASR & BASERATE\% & RETRYRATE\%\\
Partial & BASEPARTIAL & RETRYPARTIAL\\\bottomrule
\end{tabular}\end{center}
The retry activated on ACTIVATED steps. Each arm generated a separate trajectory. Small differences require repeated evaluation.
\end{frame}"""
for key,value in values.items():frame=frame.replace(key,str(value))
s=s[:a]+frame+s[z:]
s=s.replace("Live benchmark ASR when the retry activates. Archived attack traces could not measure this effect.","Repeat the full benchmark with independent judging and explicit source-priority handling.")
deck.write_text(s)
