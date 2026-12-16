"""Tests for the unit-aware number check and the number trace (Milestone 6, R4; former B4, B5).

Values are computed by hand in each test. Cotton is published in bales of 170 kg, so
1,250,000 bales = 212,500,000 kg = 212,500 tonnes = 2.125 lakh tonnes.
"""

from __future__ import annotations

from decimal import Decimal

from analyst.contracts.common import CellRef
from analyst.tools.numbers import Evidence, verify_numbers


def cell(value: float, row: int, column: str = "value", unit: str | None = None) -> Evidence:
    return Evidence(Decimal(str(value)), "cell", cell=CellRef(row=row, column=column), unit=unit)


# --- Rounding to the stated precision ---------------------------------------------------------


def test_rounding_to_the_written_precision_is_accepted() -> None:
    """473,456 bales written as "4.7 lakh bales" (0.7% off, beyond the 0.5% tolerance)."""
    assert verify_numbers("Guntur produced about 4.7 lakh bales.", [cell(473_456, 0)]).passed


def test_a_wrong_number_still_fails() -> None:
    assert not verify_numbers("Guntur produced about 4.9 lakh bales.", [cell(473_456, 0)]).passed


def test_rounding_is_capped_for_coarse_numbers() -> None:
    """ "1.2 million" for 1,150,000: half a step is 50,000, but the 2% cap allows only 24,000."""
    assert not verify_numbers("About 1.2 million people.", [cell(1_150_000, 0)]).passed


def test_trailing_zeros_count_as_rounding() -> None:
    assert verify_numbers("Output was 470,000 tonnes.", [cell(473_456, 0)]).passed


def test_whole_percent_does_not_cover_a_decimal_far_away() -> None:
    """ "5%" for 5.4: half a step is 0.5, but the 2% cap allows only 0.1."""
    assert not verify_numbers("The rate was 5%.", [cell(5.4, 0)]).passed


# --- Units ------------------------------------------------------------------------------------


def test_bales_stated_as_tonnes_match_through_kilograms() -> None:
    evidence = [cell(1_250_000, 0, unit="bale_170kg")]
    check = verify_numbers("Cotton output was 212,500 tonnes.", evidence)
    assert check.passed
    assert (
        check.trace[0].conversion is not None and "bale_170kg = 170 kg" in check.trace[0].conversion
    )


def test_lakh_tonnes_after_a_scale_word() -> None:
    evidence = [cell(1_250_000, 0, unit="bale_170kg")]
    assert verify_numbers("Cotton output was about 2.1 lakh tonnes.", evidence).passed
    assert not verify_numbers("Cotton output was about 3 lakh tonnes.", evidence).passed


def test_jute_bales_use_180_kg() -> None:
    evidence = [cell(1_000, 0, unit="bale_180kg")]
    assert verify_numbers("Jute output was 180 tonnes.", evidence).passed
    assert not verify_numbers("Jute output was 170 tonnes.", evidence).passed


def test_quintal_prices_are_not_converted_as_masses() -> None:
    """A price per quintal has no mass base unit; "25 kg" cannot match 2,500 INR per quintal."""
    evidence = [cell(2_500, 0, unit="INR_per_quintal")]
    assert not verify_numbers("It cost 25 kg.", evidence).passed


# --- Derived values ---------------------------------------------------------------------------


def test_requested_derivation_is_traced_to_its_id_and_inputs() -> None:
    inputs = (CellRef(row=0, column="value"), CellRef(row=1, column="value"))
    evidence = [
        cell(150.0, 0),
        cell(158.1, 1),
        Evidence(
            Decimal("5.4"),
            "derived",
            derived_id="d1",
            formula="inflation_from_index",
            inputs=inputs,
        ),
    ]
    check = verify_numbers("Inflation was 5.4%.", evidence)
    assert check.passed
    assert check.trace[0].source == "derived" and check.trace[0].derived_id == "d1"
    assert check.trace[0].inputs == list(inputs)


def test_inflation_stated_without_a_derivation_is_recomputed_from_the_cells() -> None:
    """CPI 150.0 to 158.1: (158.1 - 150.0) / 150.0 x 100 = 5.4%."""
    evidence = [cell(150.0, 0), cell(158.1, 1)]
    check = verify_numbers("Inflation was 5.4%.", evidence, recompute_columns={"value"})
    assert check.passed
    trace = check.trace[0]
    assert trace.source == "recomputed"
    assert trace.formula == "|(r1:value - r0:value) / r0:value x 100|"
    assert [ref.row for ref in trace.inputs] == [0, 1]


def test_recomputation_is_off_unless_a_measure_column_is_given() -> None:
    evidence = [cell(150.0, 0), cell(158.1, 1)]
    assert not verify_numbers("Inflation was 5.4%.", evidence).passed


def test_recomputation_uses_only_the_measure_column() -> None:
    """Sample sizes 882 and 764 differ by 118; that must not support "118"."""
    evidence = [cell(29.5, 0), cell(882, 0, "sample_households"), cell(764, 0, "sample_women")]
    assert not verify_numbers("It changed by 118.", evidence, recompute_columns={"value"}).passed


def test_wrong_inflation_fails_even_with_recomputation() -> None:
    evidence = [cell(150.0, 0), cell(158.1, 1)]
    assert not verify_numbers("Inflation was 7%.", evidence, recompute_columns={"value"}).passed


def test_growth_and_difference_and_share() -> None:
    evidence = [cell(200.0, 0), cell(250.0, 1)]
    kwargs = {"recompute_columns": {"value"}}
    assert verify_numbers("It grew by 25%.", evidence, **kwargs).passed  # 50 / 200
    assert verify_numbers("It rose by 50.", evidence, **kwargs).passed  # 250 - 200
    assert verify_numbers("That is 80% of the total.", evidence, **kwargs).passed  # 200 / 250


# --- Trace ------------------------------------------------------------------------------------


def test_every_checked_number_has_a_trace_entry() -> None:
    evidence = [cell(8.2, 0), cell(3.1, 1)]
    check = verify_numbers("Kerala had 8.2% and Gujarat 4.0%.", evidence)
    assert [t.text for t in check.trace] == ["8.2%", "4.0%"]
    assert check.trace[0].matched and check.trace[0].cell == CellRef(row=0, column="value")
    assert not check.trace[1].matched and check.unmatched == ["4.0%"]


def test_plain_numbers_still_work_without_cells() -> None:
    check = verify_numbers("In 2020-21 the total was 12.5 lakh.", [1_250_000])
    assert check.passed and check.trace[0].source == "cell" and check.trace[0].cell is None


# --- Identifiers in the source record (16 Dec: prov-08 traced 29.0 but skipped 6.0) -----------

SRS_SHA = "6cd4d7123cb87a7066158de0e29516711bdf7f475c844422a9add3147812fc39"


def test_a_hash_or_version_label_is_not_read_as_a_number() -> None:
    from analyst.tools.units import parse_numbers

    for identifier in (SRS_SHA, "1.0.0+6cd4d712", "version 6cd4d712"):
        assert [m.text for m in parse_numbers(identifier) if not m.is_period] in ([], ["1.0"])
    # Ordinary forms are unchanged: an ordinal, a unit written without a space.
    assert [m.value for m in parse_numbers("the 3rd State, 170kg")] == [Decimal(3), Decimal(170)]


def test_a_number_in_the_file_hash_does_not_exempt_a_narrated_number() -> None:
    """The recorded prov-08 answer: both values must be traced, not only 29.0."""
    from analyst.agents.tool_nodes import SOURCE_IDENTIFIER_FIELDS
    from analyst.contracts.evidence import SourceRef

    source = SourceRef(
        dataset_id="srs_imr_state",
        title="Infant mortality rate (deaths per 1,000 live births), Sample Registration "
        "System, by State/UT, 2015-2019",
        publisher="Office of the Registrar General of India (via Rajya Sabha answer on "
        "data.gov.in)",
        source_table="State/UT-wise infant mortality rate (IMR), 2015-2019 (Rajya Sabha "
        "Session 256, Unstarred Question 730)",
        licence="Government Open Data License - India",
        retrieved="2026-11-03",
        dataset_version="1.0.0+6cd4d712",
        raw_sha256=SRS_SHA,
    )
    narration = (
        "In calendar year 2019, the infant mortality rate was 29.0 for Bihar and 6.0 for Kerala."
    )
    cells = [cell(29.0, 0), cell(6.0, 1)]
    for descriptor in (
        str(source.model_dump()),
        str(source.model_dump(exclude=SOURCE_IDENTIFIER_FIELDS)),
    ):
        report = verify_numbers(narration, cells, descriptors=[descriptor])
        assert [t.text for t in report.trace] == ["29.0", "6.0"]
        assert report.passed


def test_a_wrong_number_that_matches_a_hash_digit_now_fails() -> None:
    from analyst.agents.tool_nodes import SOURCE_IDENTIFIER_FIELDS

    assert "raw_sha256" in SOURCE_IDENTIFIER_FIELDS
    report = verify_numbers("Kerala's rate was 6.", [cell(29.0, 0)], descriptors=[SRS_SHA])
    assert not report.passed and report.unmatched == ["6"]
