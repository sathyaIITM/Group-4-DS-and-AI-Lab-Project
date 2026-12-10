"""Evidence and Data Provenance Report (Milestone 6 enhancement, items P1-P8).

``build_provenance(bundle, state, catalogue)`` turns the evidence bundle and the final run state of
an answered turn into a ``ProvenanceReport``. Every field comes from the catalogue, the resolved
plan, the executed SQL, the result rows, the derivations, the number check and the data; no
model is called anywhere in this module (P8).

Fields of ``ProvenanceReport`` (agreed interface for the API reply and the evidence panel):

- ``report_id``, ``run_id``, ``question``, ``built_at``, ``method``: identity and how it was made.
- **P1** ``source``: title, publisher, source table, dataset id, ``obs_<d>`` table, dataset
  version, retrieval date, raw-file SHA-256, licence.
- **P2** ``scope``: indicators (id, label, unit), places (as asked, as matched, level, code),
  periods (as asked, label, type, start, end, default applied), categories, all-places level,
  operation; all from the resolved plan, never from the narration.
- **P3** ``filters`` (each condition of the executed SQL's WHERE clause: column, operator,
  values, text) and ``calculation`` (aggregate functions, GROUP BY, ORDER BY, LIMIT, and each
  derived value with its formula, input cells and output).
- **P4** ``result``: executed SQL, its plain statement, columns, the first ``MAX_RESULT_ROWS``
  rows, the total row count and the run time.
- **P5** ``quality``: ``evidence.quality.summarise_quality`` of the rows the plan covers (flag
  counts, flagged rows, missing places, periods and months, table caveats), with the answer's
  caveats and assumptions.
- **P6** ``comparison``: for rankings, comparisons and superlatives, the full comparison set
  (same indicator, period and filters, grouped by the compared dimension, ordered), from a
  second read-only query built from the plan and run through the SQL guard.
- **P7** ``numbers``: each number of the answer with its source (result cell, derived value or a
  value recomputed from cells), and the counts traced and not traced.
- ``gaps``: parts that could not be built, with the reason (the report is never withheld for
  them, and the answer never fails because of them).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, Any

import sqlglot
from pydantic import Field
from sqlglot import exp

from analyst.contracts import Contract, EvidenceBundle
from analyst.contracts.checks import NumberTrace
from analyst.contracts.common import IndicatorRef
from analyst.contracts.plan import InterpretationPlan
from analyst.evidence.quality import QualitySummary, plan_filters, summarise_quality
from analyst.tools.sql_runner import ReadOnlyDatabase

if TYPE_CHECKING:
    from analyst.agents.state import AnalystState

PROCESSED = Path("data/processed")
MAX_RESULT_ROWS = 50
MAX_COMPARISON_ROWS = 100
METHOD = (
    "Built by code from the catalogue, the resolved plan, the executed query, its result rows, "
    "the derivations, the number check and the data; no language model writes any part of it."
)

# Plan operations whose answer is a comparison of places, groups or periods (P6).
COMPARISON_OPERATIONS = {"ranking", "comparison"}
SUPERLATIVE = re.compile(
    r"\b(highest|lowest|largest|smallest|most|least|maximum|minimum|top|bottom|best|worst|"
    r"rank\w*|compared?|comparison|versus|vs\.?)\b",
    re.IGNORECASE,
)

# Formulas of the derivation operations; A is the first input cell, B the second (for a change,
# A is the earlier period and B the later one; for a share, A is the part and B the total).
FORMULAS: dict[str, str] = {
    "pct_change": "(B - A) / A x 100",
    "inflation_from_index": "(B - A) / A x 100, with A the index twelve months before B",
    "change_pp": "B - A, in percentage points",
    "difference": "B - A",
    "cagr": "((B / A)^(1 / n) - 1) x 100, with n the number of years from A to B",
    "share": "A / B x 100 (part over total)",
    "per_capita": "A / B (value over population)",
    "mean": "sum of the inputs / number of inputs",
    "weighted_mean": "sum of (input x weight) / sum of weights",
    "rank": "position after ordering the inputs",
}


# --- Report contract -------------------------------------------------------------------------


class ProvenanceSource(Contract):
    """P1: the published source and the table the answer was read from."""

    dataset_id: str
    title: str
    publisher: str
    source_table: str
    obs_table: str
    dataset_version: str
    retrieved: str
    raw_sha256: str
    licence: str


class ScopePlace(Contract):
    """A place as the user wrote it and as matched in the table."""

    requested: str
    name: str
    level: str
    code: str


class ScopePeriod(Contract):
    """A period as the user wrote it and the window used."""

    requested: str
    label: str
    type: str
    start: date
    end: date
    default_applied: str | None = None


class ProvenanceScope(Contract):
    """P2: indicator, area and period, from the resolved plan."""

    indicators: list[IndicatorRef]
    places: list[ScopePlace]
    all_places_level: str | None
    periods: list[ScopePeriod]
    categories: dict[str, list[str]]
    operation: str


class SqlFilter(Contract):
    """P3: one condition of the executed query's WHERE clause."""

    column: str | None
    operator: str
    values: list[str]
    text: str


class InputCell(Contract):
    """A result cell used as the input of a derived value."""

    row: int
    column: str
    value: str | int | float | bool | None
    label: str


class DerivedStep(Contract):
    """P3: a derived value with its formula, inputs and output."""

    id: str
    op: str
    formula: str
    inputs: list[InputCell]
    output: Decimal | None
    unit: str
    status: str
    note: str | None = None


class ProvenanceCalculation(Contract):
    """P3: how the result was computed: aggregation, grouping, order, limit and derivations."""

    aggregations: list[str]
    group_by: list[str]
    order_by: list[str]
    limit: int | None
    excludes_total_rows: bool
    derived: list[DerivedStep]


class ProvenanceResult(Contract):
    """P4: the executed query and its result (capped preview with the total row count)."""

    sql: str
    statement: str
    columns: list[str]
    rows: list[list[str | int | float | bool | None]]
    row_count: int
    rows_shown: int
    exec_ms: int


class ProvenanceQuality(Contract):
    """P5: flags and gaps of the rows used, and the answer's caveats and assumptions."""

    summary: QualitySummary | None
    caveats: list[str]
    assumptions: list[str]


class ComparisonTable(Contract):
    """P6: the full comparison set behind a ranking, comparison or superlative."""

    dimension: str
    sql: str
    columns: list[str]
    rows: list[list[str | int | float | bool | None]]
    row_count: int
    truncated: bool
    in_answer: list[bool]


class NumberTraceSummary(Contract):
    """P7: where each number of the answer comes from."""

    traced: int
    untraced: int
    all_traced: bool | None
    items: list[NumberTrace]


class ProvenanceReport(Contract):
    """The Evidence and Data Provenance Report of one answered turn."""

    report_id: str
    run_id: str
    question: str
    built_at: datetime
    method: str = METHOD
    source: ProvenanceSource
    scope: ProvenanceScope
    filters: list[SqlFilter]
    calculation: ProvenanceCalculation
    result: ProvenanceResult
    quality: ProvenanceQuality
    comparison: ComparisonTable | None = None
    numbers: NumberTraceSummary | None = None
    gaps: list[str] = Field(default_factory=list)


# --- P1, P2 ----------------------------------------------------------------------------------


def _source(bundle: EvidenceBundle, catalogue: Mapping[str, Mapping[str, Any]]) -> ProvenanceSource:
    plan = bundle.plan
    ref = bundle.sources[0] if bundle.sources else None
    table = catalogue.get(plan.dataset_id, {})

    def pick(field: str) -> str:
        value = getattr(ref, field, None) if ref is not None else None
        if value in (None, "", "unknown"):
            value = table.get(field)
        return str(value) if value not in (None, "") else "unknown"

    return ProvenanceSource(
        dataset_id=plan.dataset_id,
        title=pick("title"),
        publisher=pick("publisher"),
        source_table=pick("source_table"),
        obs_table=plan.obs_table,
        dataset_version=pick("dataset_version"),
        retrieved=pick("retrieved"),
        raw_sha256=pick("raw_sha256"),
        licence=pick("licence"),
    )


def _scope(plan: InterpretationPlan) -> ProvenanceScope:
    return ProvenanceScope(
        indicators=list(plan.indicators),
        places=[
            ScopePlace(requested=p.requested, name=p.name, level=p.level, code=p.code)
            for p in plan.places
        ],
        all_places_level=plan.all_places_level,
        periods=[
            ScopePeriod(
                requested=w.requested,
                label=w.label,
                type=w.type,
                start=w.start,
                end=w.end,
                default_applied=w.default_applied,
            )
            for w in plan.periods
        ],
        categories=dict(plan.categories),
        operation=plan.operation,
    )


# --- P3 --------------------------------------------------------------------------------------


def _conjuncts(node: exp.Expression) -> list[exp.Expression]:
    """Split a condition on its top-level ANDs (parentheses removed)."""
    while isinstance(node, exp.Paren):
        node = node.this
    if isinstance(node, exp.And):
        return _conjuncts(node.left) + _conjuncts(node.right)
    return [node]


def _literal(node: exp.Expression) -> str:
    if isinstance(node, exp.Literal):
        return str(node.this)
    return node.sql(dialect="duckdb")


_OPERATORS: dict[type[exp.Expression], str] = {
    exp.EQ: "=",
    exp.NEQ: "!=",
    exp.GT: ">",
    exp.GTE: ">=",
    exp.LT: "<",
    exp.LTE: "<=",
    exp.Like: "LIKE",
    exp.ILike: "ILIKE",
}


def _filter(node: exp.Expression) -> SqlFilter:
    text = node.sql(dialect="duckdb")
    negated = isinstance(node, exp.Not)
    inner = node.this if negated else node
    column: str | None = None
    operator = "condition"
    values: list[str] = []
    if isinstance(inner, exp.In):
        column = inner.this.sql(dialect="duckdb") if inner.this else None
        operator = "NOT IN" if negated else "IN"
        values = [_literal(v) for v in inner.expressions]
    elif isinstance(inner, exp.Between):
        column = inner.this.sql(dialect="duckdb")
        operator = "NOT BETWEEN" if negated else "BETWEEN"
        values = [_literal(inner.args["low"]), _literal(inner.args["high"])]
    elif isinstance(inner, exp.Is):
        column = inner.this.sql(dialect="duckdb")
        operator = "IS NOT" if negated else "IS"
        values = [_literal(inner.expression)]
    elif type(inner) in _OPERATORS and isinstance(inner, exp.Binary):
        left, right = inner.left, inner.right
        if isinstance(right, exp.Column) and not isinstance(left, exp.Column):
            left, right = right, left
        column = left.sql(dialect="duckdb")
        operator = ("NOT " if negated else "") + _OPERATORS[type(inner)]
        values = [_literal(right)]
    return SqlFilter(column=column, operator=operator, values=values, text=text)


def sql_filters(sql: str) -> list[SqlFilter]:
    """Every condition of the WHERE clauses of a query (outer query and subqueries)."""
    try:
        tree = sqlglot.parse_one(sql, read="duckdb")
    except sqlglot.errors.ParseError:
        return []
    filters: list[SqlFilter] = []
    for where in tree.find_all(exp.Where):
        filters.extend(_filter(node) for node in _conjuncts(where.this))
    return filters


def _calculation(bundle: EvidenceBundle) -> ProvenanceCalculation:
    aggregations: list[str] = []
    group_by: list[str] = []
    order_by: list[str] = []
    limit: int | None = None
    try:
        tree = sqlglot.parse_one(bundle.sql, read="duckdb")
    except sqlglot.errors.ParseError:
        tree = None
    if tree is not None:
        aggregations = list(
            dict.fromkeys(f.sql(dialect="duckdb") for f in tree.find_all(exp.AggFunc))
        )
        for group in tree.find_all(exp.Group):
            group_by += [g.sql(dialect="duckdb") for g in group.expressions]
        order = tree.args.get("order")
        if order is not None:
            order_by = [o.sql(dialect="duckdb") for o in order.expressions]
        limit_node = tree.args.get("limit")
        if limit_node is not None:
            with_value = limit_node.expression
            if isinstance(with_value, exp.Literal) and with_value.is_int:
                limit = int(with_value.this)
    columns = [c.name for c in bundle.result.columns]
    rows = bundle.result.rows
    derived = []
    for value in bundle.derived:
        inputs = []
        for cell in value.inputs:
            raw = (
                rows[cell.row][columns.index(cell.column)]
                if 0 <= cell.row < len(rows) and cell.column in columns
                else None
            )
            inputs.append(
                InputCell(
                    row=cell.row,
                    column=cell.column,
                    value=raw,
                    label=_row_label(rows[cell.row], columns) if 0 <= cell.row < len(rows) else "",
                )
            )
        derived.append(
            DerivedStep(
                id=value.id,
                op=value.op,
                formula=FORMULAS.get(value.op, value.op),
                inputs=inputs,
                output=value.output,
                unit=value.unit,
                status=value.status,
                note=value.note,
            )
        )
    return ProvenanceCalculation(
        aggregations=aggregations,
        group_by=group_by,
        order_by=order_by,
        limit=limit,
        excludes_total_rows=bundle.plan.exclude_total_rows,
        derived=derived,
    )


def _row_label(row: Sequence[Any], columns: Sequence[str]) -> str:
    """The text cells of a row (place, period, group), to name a derived value's input."""
    return ", ".join(
        str(cell)
        for name, cell in zip(columns, row, strict=False)
        if isinstance(cell, str) and not name.endswith(("_code", "_id"))
    )


# --- P4, P5 ----------------------------------------------------------------------------------


def _result(bundle: EvidenceBundle) -> ProvenanceResult:
    result = bundle.result
    rows = [list(row) for row in result.rows[:MAX_RESULT_ROWS]]
    return ProvenanceResult(
        sql=result.sql,
        statement=bundle.statement,
        columns=[c.name for c in result.columns],
        rows=rows,
        row_count=result.row_count,
        rows_shown=len(rows),
        exec_ms=result.exec_ms,
    )


# --- P6 --------------------------------------------------------------------------------------


def needs_comparison(plan: InterpretationPlan, question: str) -> bool:
    """A ranking, a comparison, or a superlative or comparative word in the question."""
    return (
        plan.operation in COMPARISON_OPERATIONS
        or plan.order is not None
        or bool(SUPERLATIVE.search(question))
    )


def comparison_dimension(plan: InterpretationPlan, columns: set[str]) -> str:
    """The column the answer compares: places, else a group with several values, else periods."""
    if plan.all_places_level or len(plan.places) != 1:
        return "geo_name"
    for column, values in plan.categories.items():
        if len(values) > 1 and column in columns:
            return column
    if len(plan.periods) > 1:
        return "period_label"
    return "geo_name"


def comparison_query(plan: InterpretationPlan, columns: set[str]) -> tuple[str, str]:
    """The read-only query of the comparison set (P6) and its dimension, built from the plan.

    Same indicators, periods, groups and total-row rule as the answer. When the dimension is the
    place and the plan names one place or none, the comparison takes every place of that level
    (the State-wise table behind "which State had the highest ...").
    """
    dimension = comparison_dimension(plan, columns)
    scoped = plan
    if dimension == "geo_name" and len(plan.places) <= 1:
        level = plan.all_places_level or (plan.places[0].level if plan.places else None)
        scoped = plan.model_copy(update={"places": [], "all_places_level": level})
    if dimension in plan.categories:
        scoped = scoped.model_copy(
            update={"categories": {k: v for k, v in plan.categories.items() if k != dimension}}
        )
    where = plan_filters(scoped, columns)
    wanted = ["geo_name", "geo_level", "period_label", "indicator_id"]
    wanted += [c for c in plan.categories if c in columns]
    wanted += ["value", "quality_flag"]
    select = [c for c in dict.fromkeys([dimension, *wanted]) if c in columns]
    direction = "ASC" if plan.order == "asc" else "DESC"
    if not re.fullmatch(r"obs_[a-z][a-z0-9_]*", plan.obs_table):
        raise ValueError("invalid observation table name")
    # Identifiers are the table's own columns and a validated table name; values are quoted by
    # plan_filters; the query is run through the read-only SQL guard.
    clauses = [f"SELECT {', '.join(select)} FROM {plan.obs_table}"]  # noqa: S608
    if where:
        clauses.append("WHERE " + " AND ".join(where))
    clauses.append(f"ORDER BY value {direction} NULLS LAST, {dimension}")
    clauses.append(f"LIMIT {MAX_COMPARISON_ROWS + 1}")
    return " ".join(clauses), dimension


def build_comparison(
    plan: InterpretationPlan,
    answer_rows: Sequence[Sequence[Any]],
    database: ReadOnlyDatabase,
) -> ComparisonTable:
    """Run the comparison query on the read-only database (through the SQL guard)."""
    columns = {name for name, _ in database.describe(plan.obs_table)}
    sql, dimension = comparison_query(plan, columns)
    names, rows = database.run(sql)
    truncated = len(rows) > MAX_COMPARISON_ROWS
    rows = rows[:MAX_COMPARISON_ROWS]
    answer_cells = {cell for row in answer_rows for cell in row if isinstance(cell, str)}
    key = names.index(dimension)
    return ComparisonTable(
        dimension=dimension,
        sql=sql,
        columns=list(names),
        rows=[[_plain(cell) for cell in row] for row in rows],
        row_count=len(rows),
        truncated=truncated,
        in_answer=[str(row[key]) in answer_cells for row in rows],
    )


def _plain(cell: Any) -> str | int | float | bool | None:
    if cell is None or isinstance(cell, str | int | float | bool):
        return cell
    if isinstance(cell, Decimal):
        return float(cell)
    return str(cell)


# --- P7 --------------------------------------------------------------------------------------


def _numbers(state: AnalystState | None) -> NumberTraceSummary | None:
    check = state.number_check if state is not None else None
    if check is None:
        return None
    traced = sum(1 for t in check.trace if t.matched)
    untraced = sum(1 for t in check.trace if not t.matched)
    return NumberTraceSummary(
        traced=traced,
        untraced=untraced,
        all_traced=(untraced == 0) if check.trace else None,
        items=list(check.trace),
    )


# --- Report ----------------------------------------------------------------------------------


def open_table(plan: InterpretationPlan, processed: Path = PROCESSED) -> ReadOnlyDatabase:
    """A read-only database over the plan's observation table."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", plan.dataset_id):
        raise ValueError("invalid dataset identifier")
    path = processed / f"obs_{plan.dataset_id}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"{path} is not present")
    return ReadOnlyDatabase({plan.obs_table: path})


def build_provenance(
    bundle: EvidenceBundle,
    state: AnalystState | None,
    catalogue: Mapping[str, Mapping[str, Any]],
    *,
    processed: Path = PROCESSED,
    database_for: Callable[[InterpretationPlan], ReadOnlyDatabase] | None = None,
) -> ProvenanceReport:
    """The provenance report of an answered turn, from the bundle, the state and the data.

    Parts that need the data (P5, P6) fail soft: the reason is listed in ``gaps``.
    """
    plan = bundle.plan
    gaps: list[str] = []
    try:
        summary: QualitySummary | None = summarise_quality(plan, processed)
    except Exception as error:
        summary = None
        gaps.append(f"quality summary not built: {error}")
    comparison = None
    question = state.question if state is not None else bundle.question
    if needs_comparison(plan, question):
        opener = database_for or (lambda p: open_table(p, processed))
        try:
            database = opener(plan)
            try:
                comparison = build_comparison(plan, bundle.result.rows, database)
            finally:
                database.close()
        except Exception as error:
            gaps.append(f"comparison table not built: {error}")
    numbers = _numbers(state)
    if numbers is None:
        gaps.append("number trace not available: the number check did not run")
    return ProvenanceReport(
        report_id=f"prov_{bundle.run_id}",
        run_id=bundle.run_id,
        question=bundle.question,
        built_at=datetime.now(UTC),
        source=_source(bundle, catalogue),
        scope=_scope(plan),
        filters=sql_filters(bundle.sql),
        calculation=_calculation(bundle),
        result=_result(bundle),
        quality=ProvenanceQuality(
            summary=summary,
            caveats=[c.text for c in bundle.caveats],
            assumptions=[a.text for a in bundle.assumptions],
        ),
        comparison=comparison,
        numbers=numbers,
        gaps=gaps,
    )


# --- Markdown --------------------------------------------------------------------------------


def _table(
    columns: Sequence[str], rows: Sequence[Sequence[Any]], marks: Sequence[bool] = ()
) -> str:
    def cell(value: Any) -> str:
        return "" if value is None else str(value).replace("|", "\\|")

    head = [*(["in answer"] if marks else []), *columns]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for index, row in enumerate(rows):
        mark = ["yes" if marks[index] else ""] if marks else []
        lines.append("| " + " | ".join([*mark, *(cell(v) for v in row)]) + " |")
    return "\n".join(lines)


def render_markdown(report: ProvenanceReport) -> str:
    """The report as Markdown, for download and for the demonstration set (P9)."""
    s, scope = report.source, report.scope
    out = [
        f"# Evidence and data provenance: {report.question}",
        "",
        f"_{report.method}_ Run `{report.run_id}`, built {report.built_at:%Y-%m-%d %H:%M} UTC.",
        "",
        "## Source (P1)",
        f"- **{s.title}**, {s.publisher}",
        f"- Source table: {s.source_table}",
        f"- Dataset `{s.dataset_id}`, table `{s.obs_table}`, version `{s.dataset_version}`",
        f"- Retrieved {s.retrieved}; raw file SHA-256 `{s.raw_sha256}`; licence: {s.licence}",
        "",
        "## Indicator, area and period (P2)",
        "- Indicator: "
        + "; ".join(f"{i.label} (`{i.indicator_id}`, {i.unit})" for i in scope.indicators),
        "- Area: "
        + (
            "; ".join(
                p.name if p.requested == p.name else f'{p.name} (asked as "{p.requested}")'
                for p in scope.places
            )
            or (f"every {scope.all_places_level}" if scope.all_places_level else "not named")
        ),
        "- Period: "
        + (
            "; ".join(
                f"{w.label} ({w.start} to {w.end})"
                + (f", {w.default_applied}" if w.default_applied else "")
                for w in scope.periods
            )
            or "not named"
        ),
    ]
    if scope.categories:
        out.append(
            "- Groups: " + "; ".join(f"{k} = {', '.join(v)}" for k, v in scope.categories.items())
        )
    out += ["", "## Filters and calculations (P3)"]
    out += [f"- `{f.text}`" for f in report.filters] or ["- No WHERE filter."]
    calc = report.calculation
    if calc.aggregations:
        out.append("- Aggregation: " + ", ".join(f"`{a}`" for a in calc.aggregations))
    if calc.group_by:
        out.append("- Grouped by: " + ", ".join(f"`{g}`" for g in calc.group_by))
    if calc.order_by:
        out.append("- Ordered by: " + ", ".join(f"`{o}`" for o in calc.order_by))
    if calc.limit is not None:
        out.append(f"- Limit: {calc.limit}")
    for step in calc.derived:
        inputs = "; ".join(
            f"{chr(65 + n)} = {cell.value} ({cell.label or f'row {cell.row}'}, {cell.column})"
            for n, cell in enumerate(step.inputs)
        )
        out.append(
            f"- Derived `{step.id}` ({step.op}): {step.formula}; {inputs}; "
            f"result {step.output} {step.unit} ({step.status})"
        )
    r = report.result
    out += ["", "## Query and result (P4)", "```sql", r.sql, "```", f"_{r.statement}_", ""]
    out.append(_table(r.columns, r.rows))
    if r.row_count > r.rows_shown:
        out.append(f"\nFirst {r.rows_shown} of {r.row_count} rows.")
    out += ["", "## Missing data, quality flags and limitations (P5)"]
    q = report.quality.summary
    if q is not None:
        flags = ", ".join(f"{k}: {v}" for k, v in q.flag_counts.items()) or "none"
        out.append(f"- Rows used: {q.rows_used}; flags: {flags}")
        out += [f"- {flag}: {text}" for flag, text in q.flag_explanations.items()]
        out += [
            f"- Flagged: {f.place}, {f.period}, {f.indicator_id}: {f.flag}"
            + (f' (published as "{f.published_text}")' if f.published_text else "")
            for f in q.flagged_rows
        ]
        if q.missing_places:
            out.append("- Places with no rows: " + ", ".join(q.missing_places))
        if q.missing_periods:
            out.append("- Periods with no rows: " + ", ".join(q.missing_periods))
        if q.missing_months:
            out.append("- Months absent from the table: " + ", ".join(q.missing_months))
        out += [f"- Table caveat: {c}" for c in q.table_caveats]
    out += [f"- Caveat: {c}" for c in report.quality.caveats]
    out += [f"- Assumption: {a}" for a in report.quality.assumptions]
    if report.comparison is not None:
        c = report.comparison
        out += ["", f"## Comparison set (P6), by `{c.dimension}`", "```sql", c.sql, "```", ""]
        out.append(_table(c.columns, c.rows, c.in_answer))
        if c.truncated:
            out.append(f"\nFirst {c.row_count} rows of a longer list.")
    if report.numbers is not None:
        n = report.numbers
        out += ["", f"## Numbers in the answer (P7): {n.traced} traced, {n.untraced} not traced"]
        for item in n.items:
            if not item.matched:
                where = "not found in the result or the derived values"
            elif item.cell is not None:
                where = f"result row {item.cell.row}, column `{item.cell.column}`"
            elif item.derived_id is not None:
                where = f"derived value `{item.derived_id}`"
            else:
                where = f"recomputed: {item.formula}"
            extra = f" ({item.conversion})" if item.conversion else ""
            out.append(f'- "{item.text}": {where}{extra}')
    if report.gaps:
        out += ["", "## Parts not available"] + [f"- {g}" for g in report.gaps]
    return "\n".join(out) + "\n"


__all__ = [
    "ComparisonTable",
    "ProvenanceReport",
    "build_comparison",
    "build_provenance",
    "comparison_query",
    "needs_comparison",
    "render_markdown",
    "sql_filters",
]
