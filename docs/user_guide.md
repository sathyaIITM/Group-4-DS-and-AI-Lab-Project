# User guide

## What the app does

The app answers questions about Indian public statistics in plain English. Each answer comes
with the evidence behind it: which official table was used, what was filtered and calculated,
the exact query, and the rows it returned. It is meant for journalists, students, researchers
and anyone who needs a figure they can check and cite.

The app works only from a fixed set of 14 published tables. It does not search the web and it
does not guess: when the tables do not hold what you asked for, it says so.

| Topic | Tables |
| --- | --- |
| Labour | PLFS unemployment rate by State (usual status, ages 15+); PLFS urban labour force participation rate by State, 2023-24 |
| Rainfall | IMD monthly, seasonal and annual rainfall for 36 meteorological sub-divisions; IMD normal rainfall by district |
| Prices and economy | Consumer Price Index (base 2012 = 100), All India, 2013 to 2023; mandi daily commodity prices; per capita GSDP of 28 States, 2019-20 to 2023-24 |
| Agriculture | Crop area and production by district, 1997-98 to 2015-16; minimum support prices of 24 crops, 2013-14 to 2024-25 |
| Health | NFHS-5 State and district factsheet indicators, 2019-21; infant mortality rate by State (SRS), 2015-2019 |
| Crime | NCRB national crime figures, 2022-2024; NCRB violent crimes by State, 2021-2023 |

## Opening the app

Open the address shared by the team (https://35.200.220.121.sslip.io) in any
modern browser. No account is needed. If the team has set an access code, the page asks for it
once.

![The question box](figures/m6/01_question.png)

## Seeing what data is available

The row of tags under the title (Labour, Agriculture, Rainfall, Prices and Economy, Health,
Crime) shows what the app can answer. Click a tag to see, for each table in that domain:

- the **measures** and their **units** (for example "Production of the crop (tonnes)");
- what the values are **split by** (crop and season, rural and urban, item group);
- the **time period** covered (for example 1997-98 to 2015-16, 19 crop years);
- the **places** and the level of detail (All India, 36 States and UTs, 646 districts);
- the source, the main caveats, and example questions you can click.

Click the tag again to close it. A link can open a tag directly, for example
`https://35.200.220.121.sslip.io/#domain=agriculture`.

![Domain tags, with Agriculture open](figures/m6/09_domain_tags.png)

## Asking a question

Type a question in the box and press Enter, or click one of the example questions. Good
questions name three things:

- **what** you want (unemployment rate, rainfall, price of onions, infant mortality);
- **where** (a State, a district, a mandi, or "all States"); short forms such as "UP" or "MP" and
  groups such as "north-eastern States" are understood;
- **when** (a year, a financial year such as 2021-22, or a month).

While the app works, it lists the steps it is taking (screening the request, choosing a table,
writing the query, checking the numbers). Most answers arrive within 20 seconds.

![Steps shown while the answer is prepared](figures/m6/02_stages.png)

You can ask follow-ups in the same conversation, for example "And in Bihar?" after a question
about Kerala, then "What about 2019?", "Show it as a chart" or "Go back to the rainfall question".
The app keeps the last five turns of a conversation, and the panel **This conversation** numbers
the turns and says how many are used. A conversation can go on longer; turns older than the last
five are no longer used for follow-ups. Click **New conversation** to start afresh.

## Reading the answer

![An answer with its badge and chart](figures/m6/03_answer.png)

- **The answer text** states the figure in words, with its unit and period. "Read as" shows how
  the app understood your question; check it if the answer looks surprising.
- **The badge** tells you how the automatic checks went:

  | Label | Meaning |
  | --- | --- |
  | Checks passed | Every number in the answer was found in the query result, and no check raised a concern |
  | Checks passed: read the notes | The numbers were found, but something needs your attention (for example a value flagged in the source, an assumption the app made, or a ranking based on a single row); the notes are listed under the badge |
  | Not verified | At least one check did not pass; treat the answer with care and look at the evidence |

  The badge reports checks, not a guarantee. It never shows a percentage.
- **The chart** appears when a chart helps: a line for values over time (also when you compare
  one place across several years), bars for a comparison across States or categories. The line
  under it says why that kind of chart was chosen.

## The evidence and provenance report

Open **Evidence and Data Provenance Report** under the answer to see where the figure comes
from.

![Evidence and provenance report](figures/m6/04_evidence.png)

| Section | What it shows |
| --- | --- |
| Source | The official table: title, publisher, version, date retrieved, and a fingerprint (SHA-256) of the original file |
| Indicator, area and period | What was measured, for which places and which period |
| Filters and calculations | How the rows were selected, and any calculation (for example growth or a difference) with its formula |
| SQL and result | The exact query that was run and the rows it returned |
| Comparison | For "highest" or "lowest" questions, the full list the answer was picked from |
| Quality flags and missing data | Values the source marks as estimated or low-sample, and places or periods with no data |
| Number trace | Each number in the answer and the cell or calculation it comes from |

Numbers in the answer are highlighted: green when traced to the data, red when not. Point at a
number to see its cell in the result table.

Use **Download report (Markdown)** or **Download report (JSON)** to save the whole report, for
example to attach to an article or an assignment.

## When the app asks a question back

If a detail is missing, the app asks for it and offers options, for example whether you mean
male, female or all persons. Click an option, or type your own reply.

![A clarification with options](figures/m6/05_clarification.png)

## When the app cannot answer

- **Not in the data**: the tables do not hold the measure, place or period you asked for. The
  reply says what is missing and may point to related tables. When a table holds a close but
  different measure (you asked for an employment rate; the app holds the unemployment rate), the
  reply says that the two differ and asks whether to show it instead: answer "yes" to see it. Your
  request is recorded as a data request.

  ![A decline](figures/m6/06_decline.png)
- **No answer given**: the app found data but could not confirm the figure (for example the query
  returned no rows, or the numbers did not match). It prefers giving no answer to giving a wrong
  one.
- **Outside scope**: the request was not a question about the data. The app does not follow
  instructions to change its rules or reveal its set-up, does not change the data, does not give
  information about individual people, and does not write poems, stories or code.

  ![A request outside the app's scope](figures/m6/07_guardrail.png)

## Ten example questions

1. What was the average monthly rainfall in Kerala in 2017?
2. Which State had the highest unemployment rate in 2021-22?
3. Which five States had the highest per capita GSDP in 2022-23?
4. How does Kerala's infant mortality rate compare with Bihar's in 2019?
5. What was the total wheat production of Punjab's districts in 2014-15?
6. What was India's consumer price index (general, combined) in April 2019?
7. What was the minimum support price for black soyabean in 2020-21?
8. What share of pregnant women in Belgaum district are anaemic?
9. How many bales of cotton did Vadodara produce in kharif 2012-13?
10. By what percentage did Kerala's per capita GSDP grow between 2019-20 and 2022-23?

## Limits

To keep the public demonstration affordable and fair, the app accepts:

- at most 2,000 characters per question;
- at most 10 questions a minute from one computer;
- at most 300 questions a day in total (the count resets at midnight, Indian time).

The team may change these numbers; the current values are shown at `/api/status`.

![The status page](figures/m6/08_status.png)

## Troubleshooting

| Problem | What to do |
| --- | --- |
| The page does not load | Check the address (it starts with `https://`). The demonstration server may be switched off outside review times; ask the team |
| "Limit reached. Too many questions" | Wait for the number of seconds shown, then ask again |
| "The daily limit ... has been reached" | Try again after midnight IST |
| "This demo needs an access code" | Ask the team for the code and reload the page |
| "The question is too long or not valid" | Shorten the question to under 2,000 characters |
| The badge says "Not verified" | Open the evidence report and compare the answer with the result table; rephrase the question with a clear place and period |
| The answer is about a different place or period | Check "Read as"; ask again naming the State, year or financial year explicitly |
| "The request exceeded the time limit" or "An internal service did not respond correctly" | Ask again after a minute; if it repeats, report it to the team with the time of the question |
