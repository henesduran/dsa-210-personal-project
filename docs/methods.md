# Methods checklist

The mistakes this kind of project invites, where each one would show up in my data, and what I do about it. Every analysis in `notebooks/` is checked against this list.

| # | Pitfall | Where it would bite here | What I do |
|---|---|---|---|
| 1 | **Accuracy paradox** | Only 8 of ~70 laptop days are exam days. A model that always says "not an exam day" scores ~90% accuracy. | Always report the majority-class baseline next to any score. Use balanced accuracy and per-class recall, and show the confusion matrix normalised by true class. |
| 2 | **Leakage through time** | A random train/test split on daily data lets the model learn from days after the ones it is tested on. | Split by time: train on earlier days, test on later ones. Features only use information available up to that day (trailing windows, never centred ones). |
| 3 | **Trend confounding** | My AI use rises across the semester and the exams cluster in the second half. Exam days would look "high" even if exams changed nothing. | Compare each exam window with nearby days (a local baseline), not with the semester average. |
| 4 | **Non-independent days** | Consecutive days resemble each other, so a plain t-test treats 70 days as 70 independent samples and overstates significance. | Permutation tests that keep the time structure, and honesty that the real sample size is closer to the number of exams than the number of days. |
| 5 | **Overlapping exam windows** | CS435, CS303 and DSA210 were on 13, 14 and 15 November. Their "3 days before" windows overlap almost completely. | Treat exams less than 3 days apart as one exam cluster, so no day is counted twice. |
| 6 | **Missing data read as zero (or zero read as missing)** | The phone starts on 7 Nov, the Claude export ends on 28 Nov, the music source switches on 18 Nov. | Inside a source's coverage, a day with no events is a real zero; outside it, the value is missing. Coverage is plotted before anything else (notebook 01). A source switch is never read as a behaviour change. |
| 7 | **Generalising from a handful of outcomes** | 8 exams, scores all between 88 and 99 (a ceiling). | No claim that AI use changed my grades. Exam-level results stay descriptive. |
| 8 | **Selective reporting** | Testing many things and showing only what came out significant. | The research questions are fixed in the README. Null results are reported like any other result. |
| 9 | **Unvalidated labels** | Activity and course labels come from rules plus my own corrections. | Report how each label was produced and how it was checked: 150 window titles hand-reviewed; the screen-context method for deleted chats agrees with content labels on 79% of 292 checkable messages; the two music sources agree on ~99% of plays where they overlap. |
