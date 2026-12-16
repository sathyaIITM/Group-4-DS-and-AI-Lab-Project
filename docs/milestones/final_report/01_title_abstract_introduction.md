# A Self-Improving Analyst Agent for Indian Public Data

**Final Project Report**

DS & AI Lab, Generative AI track. Group 4.

| Member | Roll number | Track |
| --- | --- | --- |
| Shaoni Samanta | 21f1003157 | T1 Data and Tools |
| Shivanshu Gupta | 22f3002985 | T2 Agent |
| Sathya Prakash | 21f1006001 | T3 Model and Evaluation |
| Ashmit Ghose | 24f1001827 | T4 Operations and Deployment |

Repository: https://github.com/sathyaIITM/Group-4-DS-and-AI-Lab-Project. Date: 10 December 2026; revised 15 December 2026 (Sections 2, 3.2, 3.3, 6.5, 7.5, 7.10, 8.3, 8.4 and 9: corrections, and
measurements in the form of the Milestone 1 plan from the committed runs; the evaluated results are
unchanged).

---

## 2. Abstract

Indian public statistics are openly published but hard to use correctly, and general-purpose
chatbots answer questions about them fluently and often wrongly, with no way to check the figure.
This project builds an analyst agent that answers plain-English questions about a frozen catalogue
of 14 tables from data.gov.in (labour, rainfall, prices, agriculture, health and crime; 723,169
observations) and shows how each answer was obtained. The agent is a fixed LangGraph workflow: a
hosted language model writes the structured intent, the SQL and the narration; small decision
models take the routing decisions; and code resolves places and periods, executes read-only SQL,
computes derived values and checks every stated number and claim against the result. A Kev-0.8B
decision model, fine-tuned with LoRA on the team's routing data and calibrated by temperature
scaling, takes the domain decision with a cascade to a hosted model when unsure; on 198
human-labelled messages it scores 0.975 against 0.970 for the hosted reference, with an expected
calibration error of 0.024. Each answer carries an Evidence and Data Provenance Report built from
the execution record: source and version, indicator, place and period, filters and calculations,
the query and its result, the comparison set for rankings, quality flags and missing data, and
the trace of every number. On a frozen test set of 140 questions, end-to-end success rose from
0.650 (Milestone 4 design with Milestone 5 fixes) to 0.690 (prompt-optimised version) and
0.814 for the final version (mean of three runs; 0.829 on 39 held-out items), significantly above
both earlier versions, with incorrect answers, unnecessary declines and unnecessary clarifications
reported separately (11.3, 2.7 and 4.0 a run). The system is
deployed as a web application and a REST API at https://35.200.220.121.sslip.io (running for
reviews; the virtual machine may be stopped at other times).

---

## 3. Introduction

### 3.1 Problem

Data.gov.in and the ministries publish thousands of statistical tables, but a journalist checking
a claim such as "Kerala has the highest unemployment rate" meets several obstacles: finding the
right table; reading a layout with years as columns and footnote markers inside values; knowing
that PLFS reports July-June survey years, that IMD reports rainfall by meteorological
sub-division rather than by State, that NFHS-5 withholds or brackets values based on few cases,
and that cotton is counted in bales of 170 kg; and then computing the figure correctly. General
chatbots answer such questions without showing a source and sometimes invent figures. The
project's users are journalists and fact-checkers, with students, researchers and NGO staff as
secondary users.

### 3.2 Objective

A non-expert should get a correct, explained and verifiable answer within about 30 seconds, and
the system should decline or ask rather than guess when the data cannot answer. Eight objectives
were set in Milestone 1:

| Objective | Target |
| --- | --- |
| O1 Execution accuracy | Above v0 (provisional: at least 10 points), measured against the gold query of each test question |
| O2 Claim support | At least 0.95 of the claims in released answers supported by the result |
| O3 Calibration | Expected calibration error of the confidence badge at most 0.10, with a bootstrap interval |
| O4 Abstention precision | At least 0.85 of the declines, clarifications and abstentions justified |
| O5 Latency | First event within 1.5 s; 95th-percentile total within 20 s |
| O6 Cost | Cost per answered question and model calls per answer lower than v0 |
| O7 Measured improvement | Every version and mechanism reported (change in accuracy, calibration, calls and cost); significant gains on a frozen test set |
| O8 Chart appropriateness | At least 0.90 of charts appropriate |

### 3.3 Approach

The design separates what a language model is good at from what code must guarantee. The hosted
model (Gemini on Vertex AI) writes text: a structured reading of the question, SQL and the
narrated answer. Code does everything a figure depends on: it resolves places, periods and units
against reference data, validates and executes read-only SQL on versioned tables, computes derived
values, and checks every number and claim in the narration against the result. Routing decisions
(which step comes next, which topic a message belongs to) are taken by small decision models whose
confidence is calibrated, so that an uncertain decision can be passed to a stronger model. The
agent improves through measured versions (v0 to v5) on a frozen test set, each adding one
component. Offline, human-approved retraining and recalibration after drift (v6) was planned and
not carried out (Section 9.3).

### 3.4 Contributions

1. A curated, versioned catalogue of 14 Indian public tables with a configuration-driven
   preparation pipeline, a quality flag on every value and a data contract (Section 5).
2. A fixed agent workflow with read-only execution, deterministic checks and explicit decline and
   clarification behaviour, governed by a written rule sheet (Section 5).
3. A fine-tuned and calibrated decision model (Kev-0.8B) for the domain decision, compared with a
   second model (Laya) under one matched protocol, and a cascade to a hosted model (Section 6).
4. An evaluation with validated ground truth, a stricter scorer, blind test items, separate error
   categories and human rating (Section 7).
5. The Evidence and Data Provenance Report and a deployed application with an API (Section 8).

### 3.5 Structure of the report

Section 4 reviews related work. Section 5 describes the data and the methodology, Section 6 the
model development and tuning, Section 7 the evaluation, and Section 8 the deployment and the
documentation. Section 9 concludes. Every result cites the committed file that holds it and the
command that produced it.
