## 4. Literature Review

The review of Milestone 1 placed the project at the meeting point of five lines of work: natural
language interfaces to tabular data, retrieval-augmented generation, small decision models used
for routing, calibration and abstention with verification of answers, and the sources and access
layers for Indian public statistics. No reviewed system combined them for Indian public data with
a calibrated confidence and an evidence panel that a non-expert can read. Bracketed numbers refer
to Section 10.

### 4.1 Text-to-SQL and data-analysis agents

Text-to-SQL is the most studied way of answering questions over tables. Spider (10,181 questions
over 200 databases) [33] and BIRD (12,751 question-SQL pairs over 95 databases) [34] are the
standard benchmarks, and execution accuracy, whether the predicted query returns the reference
result, is their main measure. At publication the best model tested on BIRD reached 40.08% execution
accuracy against 92.96% for human annotators [34]; decomposed in-context prompting with
self-correction (DIN-SQL) [35] and multi-stage retrieval and selection (CHESS) [36] have since
raised the figure considerably. Data-analysis agents extend the task to code: DA-Code [17] and
InfiAgent-DABench [18] score analyses written by agents against reference answers, and agents
commonly choose each step with a language-model call that interleaves reasoning and acting [32].
Commercial assistants for organisational data, such as Snowflake Cortex Analyst [21] and
Databricks Genie [22], report high accuracy when a data team has written a semantic model of the
warehouse; the figures are self-reported on private benchmarks.

These benchmarks use curated databases, report no calibrated confidence and contain no question
that the database cannot answer. Query generation is also advancing quickly. The project therefore
does not train a query model: SQL is written by a hosted model from a structured plan, validated
before execution and run read-only, and execution accuracy is kept as the primary answer measure
(objective O1). It departs from the benchmarks in what it adds around the query: questions the
catalogue cannot answer, Indian survey conventions, and checks of every figure in the narration.

### 4.2 Retrieval-augmented generation over catalogues and metadata

Retrieval-augmented generation grounds a model's output in retrieved passages [37], and dense
passage retrieval learns the embedding similarity used to find them [38]; recall@k and mean
reciprocal rank are the usual measures. DataGemma is the closest precedent to this project: it
grounds a language model in Data Commons statistics either by emitting data queries in the answer
or by placing retrieved tables in the prompt [16]. It is not specific to India, shows no executed
query to the reader and reports no calibrated confidence.

The project retrieves over metadata rather than over documents: one entry per table, its
indicators, guidance cards that state survey conventions, and verified question-and-query
examples. Retrieval is hybrid (BM25 fused with BGE embeddings [42]), and the retrieved entries
restrict the values the model may choose in its structured intent. The catalogue audit of Milestone 4
reported recall at 4 and mean reciprocal rank for this retriever, as the retrieval literature does. Unlike DataGemma, every
answer shows the executed query, the source table and version, and the rows used.

### 4.3 Small decision models, routing and calibration

Cascades and routers reserve expensive models for hard inputs: FrugalGPT reports matching the
best single model at much lower cost [29], and RouteLLM reduces cost without a loss of quality in
its settings [30]. Tool-calling decisions remain error-prone even for large models [31]. A newer
class of decision models reads a state and typed questions and returns probabilities in one
forward pass instead of generated text: TypeSafe AI's hosted Jev [5][6], and the open Kev models
built on Qwen3.5 with a LoRA adapter [7][8], with Laya on ModernBERT [9] and other open checkpoints
[10][11]. Their reported accuracy is self-reported; the Kev-0.8B model card reports weak zero-shot
results on knowledge-heavy questions and on tool routing [8], and fine-tuning is reported to
narrow the gap [7][9]. Neural networks are often poorly calibrated, and temperature scaling is a
simple correction that leaves the ranking of answers unchanged [1]; expected calibration error
[45] measures the remaining gap.

The project applies the cascade principle to the agent's control decisions rather than to its
answers. Kev-0.8B was fine-tuned with LoRA [40] on the team's routing data, calibrated by
temperature scaling on a held-out split, and gated against Jev before use; uncertain domain
decisions inside a calibrated band are re-asked to Jev. Because the gains reported in this
literature were measured on other tasks, the project measures them on its own decisions
(Section 6) instead of assuming them.

### 4.4 Abstention, selective prediction and verification

Selective classification trades coverage for lower risk by allowing a model to decline [14], and
a survey of abstention in language models organises the reasons for declining by query, model and
human values [15]. Language models can estimate whether their own answer is correct [2]. Trained
verifiers improve accuracy on mathematical word problems [12], and step-level supervision
outperforms supervision of the final answer [13]. Judges built from language models agree with
human raters in most cases but show position, verbosity and self-enhancement bias [3], and panels
of smaller judges can match a single large judge at lower cost [4]. Prompt and pipeline
optimisation offers a further lever on such systems: DSPy compiles language-model pipelines
against a metric [19], GEPA evolves prompts by reflection on failures [20], and TextGrad treats
written feedback as a gradient [39].

The review found no benchmark for declining because the requested data is absent from a
catalogue, and no verifier applied to analytic answers over public statistics. The project
therefore treats abstention as an evaluated outcome (abstention precision, O4) with a fixed
decline when the catalogue lacks a measure, period or geographic grain, and logs each decline as
a data request. Verification in the final version is deterministic rather than learned: every
number in the narration must map to a result cell or a value derived in code, and claims of
direction, ranking, place and period are checked against the plan and the result; an untraced
number blocks the answer. The intent prompt was optimised with GEPA [20] on development items
only.

### 4.5 Indian public data and access layers

The Open Government Data Platform India lists hundreds of thousands of resources from ministries
and States [25], published under the Government Open Data License [26]; unit-level survey data,
such as the Periodic Labour Force Survey, is released separately through the statistics
ministry's microdata library [27]. In 2026 the statistics ministry launched a Model Context
Protocol server that lets artificial-intelligence tools query a growing set of official
statistical products [23][24]. These are access layers: they deliver the data but do not check
units, survey years, renamed geographies or comparability, and they report no confidence.

The project builds on these sources rather than competing with them. Its 14 tables come from
data.gov.in under the open licence, and its contribution lies in the conventions that general
tools leave to the user: survey years that run from July to June, fiscal and agricultural years,
lakh and crore, renamed and composite geographies, and official region lists.

### 4.6 The gap addressed

Taken together, the literature offers accurate query generation on curated databases, retrieval
over documents, cheap routing for generated answers, and abstention and verification studied
mainly on reasoning tasks. What it does not offer is a system that answers questions about Indian
public statistics for a non-expert, declines when the catalogue does not hold the data, shows the
evidence behind every figure in a form that person can read, and reports how often its confidence
can be trusted. The project addresses that combination, with the claim limited to its 14-table
catalogue and measured on frozen test sets rather than asserted.
