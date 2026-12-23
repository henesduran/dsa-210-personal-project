# Methods checklist

The mistakes this kind of project invites, where each one would show up in my data, and what I do about it. Every analysis in `notebooks/` is checked against this list.

| # | Pitfall | Where it would bite here | What I do |
|---|---|---|---|
| 1 | **Accuracy paradox** | 26 of the 43 days the model judges are close to an exam. Always saying "exam close" scores 60% accuracy and knows nothing. | Report balanced accuracy and the confusion matrix by true class. Compare with the same model on fake exam calendars, which average 56%, not 50%. |
| 2 | **Leakage through time** | A random train/test split on daily data lets the model learn from days after the ones it is tested on. | Split by time: train on earlier days, test on later ones. Features only use information available up to that day (trailing windows, never centred ones). |
| 3 | **Trend confounding** | My AI use rises across the semester and the exams cluster in the second half. Exam days would look "high" even if exams changed nothing. | Compare each exam window with nearby days (a local baseline), not with the semester average. |
| 4 | **Non-independent days** | Consecutive days resemble each other. A test that treats 76 days as 76 samples overstates significance. | One difference per exam period, so n = 7. Exact sign flip test (lowest possible p is 0.016) and a moved-calendar test that keeps the order of days. |
| 5 | **Overlapping exam windows** | CS435, CS303 and DSA210 were on 13, 14 and 15 November. Their "3 days before" windows overlap almost completely. | Treat exams less than 3 days apart as one exam cluster, so no day is counted twice. |
| 6 | **Missing data read as zero (or zero read as missing)** | The phone starts on 7 Nov, some chats were deleted between two Claude exports, the music source switches on 18 Nov. | Inside a source's coverage, a day with no events is a real zero; outside it, the value is missing. Coverage is plotted before anything else (notebook 01). Both Claude exports are merged. A source switch is never read as a behaviour change. |
| 7 | **Generalising from a handful of outcomes** | 9 exams, 8 scores so far, all between 88 and 99 (a ceiling). | No claim that AI use changed my grades. Exam-level results stay descriptive. |
| 8 | **Selective reporting** | I test 24 measures. One or two would pass a 0.05 check by luck. | All 24 are reported in notebook 03. Unexpected ones are called exploratory. The main result is shown under 108 different setups. |
| 9 | **Unvalidated labels** | Activity and course labels come from rules plus my own corrections. | Report how each label was produced and how it was checked: 150 window titles hand-reviewed; the screen-context method for deleted chats agrees with content labels on 75% of 296 checkable messages; the two music sources agree on ~99% of plays where they overlap. |
| 10 | **Weekday effects** | Most midterms were on weekends, and weekends differ anyway. | Repeat every test after subtracting each weekday's own mean. |
