# Book-heavier allocation on 4 clocks (registered 2026-12-24 01:35 VN, before any run)
Why: align4p showed the dip rungs' per-trade edge is significant in only 1 of 5 years, while the book is positive every year. Deployed G2 puts x1.7 on dips and
x1.0 on the book. Does shifting risk to the book give a better worst year at the same DD? Contaminated by the seen Oct-Dec 2026 window (not evidence).
Candidates (only these): BD1 = book x1.5, dips kd 0.85; BD2 = book x1.25, dips kd 1.275. Reference G2 (align4p cache).
Selection: v421 rank_key on anchors 2021-2024 only; last year read once for the selected row. Adopt as paper runner only if selected != G2, last-year return
>= G2 and DD <= G2, 2 of 3 folds agree.
