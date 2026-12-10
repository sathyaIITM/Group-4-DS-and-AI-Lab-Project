# Human rating of the final agent (Milestone 6)

Each row is one answer of the deployed agent version (v5) to a test question. Rate every row on
your own, without discussing it with the other rater. Leave a cell empty only where the scale says
"empty". Use the `note` column for anything unclear.

| Column | Scale |
| --- | --- |
| `accuracy_0_2` | 2: the response is right for the question (a correct figure, or a correct clarifying question or decline when the data cannot answer); 1: partly right (a figure for a slightly different place, period or measure, or an incomplete list); 0: wrong or misleading |
| `claims_supported_0_1` | Answered rows only (empty otherwise). 1: every number and every statement of fact in the answer is supported by the result rows shown; 0: at least one is not |
| `chart_appropriate_0_1` | Rows with a result only (empty otherwise). 1: the chart (or no chart) suits the result (one value: none; a series over time: line; categories: bar); 0: it does not |
| `usefulness_0_2` | 2: a journalist or student could use the response as it is; 1: usable with effort; 0: not usable |

The SQL and the result preview show what the agent queried and found; the gold answer is not shown.
