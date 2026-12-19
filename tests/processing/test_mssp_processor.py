"""
End-to-end integration tests for MSSPProcessor.

Uses synthetic zip fixtures (no PHI) with the DuckDB in-memory exporter.
"""

from datetime import date

import pytest

from mssp_pipeline.processing.defs.mssp_file_defs import MSSP_FILE_DEFS
from mssp_pipeline.processing.exporters.duckdb_exporter import DuckDBExporter
from mssp_pipeline.processing.processors.mssp_processor import MSSPProcessor
from tests.processing.conftest import ACO_ID, make_alr_folder, make_mssp_zip

# Use BEUR as the representative MSSP file type (simple single-pattern CSV).
BEUR_DEF = next(d for d in MSSP_FILE_DEFS if d.file_type == "BEUR")
AALR1_DEF = next(
    d for d in MSSP_FILE_DEFS if d.table_name == "AALR1_ASSIGNED_BENEFICIARIES"
)

BEUR_HEADERS = ["bene_mbi_id", "total_expenditure", "ip_expenditure"]
BEUR_ROWS = [
    ["FAKEMBI0001", "10000.00", "5000.00"],
    ["FAKEMBI0002", "20000.00", "8000.00"],
]


def _run_mssp(test_session, config, full_refresh=True):
    exporter = DuckDBExporter(schema="raw_data", full_refresh=full_refresh)
    MSSPProcessor(test_session, exporter, config).run()


def test_mssp_column_names_uppercased(test_session, test_config, raw_dir):
    """Column names from the CSV header are normalized to uppercase."""
    make_mssp_zip(raw_dir, BEUR_DEF, BEUR_HEADERS, BEUR_ROWS)
    _run_mssp(test_session, test_config)

    col_names = [
        row[0]
        for row in test_session.connection.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'raw_data' "
            "AND table_name = 'BEUR_BENEFICIARY_EXPENDITURE_UTILIZATION_REPORT'"
        ).fetchall()
    ]

    for name in col_names:
        assert name == name.upper(), f"Column '{name}' is not uppercase"


def test_mssp_row_count(test_session, test_config, raw_dir):
    """All CSV rows are loaded."""
    make_mssp_zip(raw_dir, BEUR_DEF, BEUR_HEADERS, BEUR_ROWS)
    _run_mssp(test_session, test_config)

    count = test_session.connection.execute(
        "SELECT COUNT(*) FROM raw_data.BEUR_BENEFICIARY_EXPENDITURE_UTILIZATION_REPORT"
    ).fetchone()[0]

    assert count == len(BEUR_ROWS)


def test_mssp_file_date_is_today(test_session, test_config, raw_dir):
    """FILE_DATE is today() since MSSP filenames carry no date component."""
    make_mssp_zip(raw_dir, BEUR_DEF, BEUR_HEADERS, BEUR_ROWS[:1])
    _run_mssp(test_session, test_config)

    file_date = test_session.connection.execute(
        "SELECT DISTINCT FILE_DATE "
        "FROM raw_data.BEUR_BENEFICIARY_EXPENDITURE_UTILIZATION_REPORT"
    ).fetchone()[0]

    assert file_date == date.today()


def test_mssp_metadata_columns(test_session, test_config, raw_dir):
    """FILE_PATH has no zip:// prefix; DIRECTORY_NAME ends with .zip."""
    make_mssp_zip(raw_dir, BEUR_DEF, BEUR_HEADERS, BEUR_ROWS[:1])
    _run_mssp(test_session, test_config)

    row = test_session.connection.execute(
        "SELECT FILE_PATH, DIRECTORY_NAME, FILE_NAME "
        "FROM raw_data.BEUR_BENEFICIARY_EXPENDITURE_UTILIZATION_REPORT LIMIT 1"
    ).fetchone()
    file_path, dir_name, file_name = row

    assert not file_path.startswith("zip://")
    assert f"P.{ACO_ID}.ACO" in dir_name  # bundle path structure is present
    assert file_name is not None and len(file_name) > 0


def test_mssp_union_by_name(test_session, test_config, raw_dir):
    """Two CSVs with different column sets are unioned correctly (union_by_name=true).
    The second file has an extra column; rows from both files appear in the output."""
    # First bundle: standard columns
    make_mssp_zip(
        raw_dir,
        AALR1_DEF,
        headers=["bene_mbi_id", "aco_id"],
        rows=[["FAKEMBI0001", "A0001"]],
        bundle_suffix="_BNMRK",
    )
    # Second bundle: same columns plus an extra one
    make_mssp_zip(
        raw_dir,
        AALR1_DEF,
        headers=["bene_mbi_id", "aco_id", "extra_col"],
        rows=[["FAKEMBI0002", "A0001", "extra_value"]],
        bundle_suffix="_STLMT",
    )
    _run_mssp(test_session, test_config)

    count = test_session.connection.execute(
        "SELECT COUNT(*) FROM raw_data.AALR1_ASSIGNED_BENEFICIARIES"
    ).fetchone()[0]

    assert count == 2


def test_mssp_handles_quotes_in_zip_paths(test_session, test_config, raw_dir):
    make_mssp_zip(raw_dir, BEUR_DEF, BEUR_HEADERS, BEUR_ROWS, bundle_suffix="_Q'1")
    _run_mssp(test_session, test_config)

    count = test_session.connection.execute(
        "SELECT COUNT(*) FROM raw_data.BEUR_BENEFICIARY_EXPENDITURE_UTILIZATION_REPORT"
    ).fetchone()[0]

    assert count == len(BEUR_ROWS)


ALR_HEADERS = ["bene_mbi_id", "aco_id"]


def _alr_rows(test_session, table="AALR1_ASSIGNED_BENEFICIARIES"):
    return test_session.connection.execute(
        f"SELECT BENE_MBI_ID, FILE_PATH, DIRECTORY_NAME, FILE_NAME "
        f"FROM raw_data.{table} ORDER BY BENE_MBI_ID"
    ).fetchall()


@pytest.mark.parametrize("in_bundle", [True, False])
def test_mssp_reads_halr_folder_csvs(test_session, test_config, raw_dir, in_bundle):
    """PY2027 ALR tables delivered as plain CSVs in Y2027_ALR/ load into the AALR tables."""
    csv_path = make_alr_folder(
        raw_dir, 1, ALR_HEADERS, [["FAKEMBI2027", ACO_ID]], in_bundle=in_bundle
    )
    _run_mssp(test_session, test_config)

    assert _alr_rows(test_session) == [
        ("FAKEMBI2027", str(csv_path), str(csv_path.parent), f"HALR.{ACO_ID}.Y2027_1-1.csv"),
    ]


def test_mssp_halr_folder_tables_go_to_their_own_tables(test_session, test_config, raw_dir):
    """Each HALR table lands in its own AALR table; _1-1 does not catch _1-11-style names."""
    make_alr_folder(raw_dir, 1, ALR_HEADERS, [["FAKEMBI0001", ACO_ID]])
    make_alr_folder(raw_dir, 2, ["bene_mbi_id", "tin"], [["FAKEMBI0001", "000000000"]])
    # No table 11 exists; a name ending _1-11.csv must not load as table 1.
    make_alr_folder(raw_dir, 11, ALR_HEADERS, [["FAKEMBI0011", ACO_ID]])
    _run_mssp(test_session, test_config)

    assert [r[3] for r in _alr_rows(test_session)] == [f"HALR.{ACO_ID}.Y2027_1-1.csv"]
    assert [r[3] for r in _alr_rows(test_session, "AALR2_ASSIGNED_BENEFICIARIES_TIN")] == [
        f"HALR.{ACO_ID}.Y2027_1-2.csv"
    ]


def test_mssp_reads_zipped_and_folder_alr_together(test_session, test_config, raw_dir):
    """The pre-2027 zipped ALR still loads beside a PY2027 folder delivery."""
    make_mssp_zip(raw_dir, AALR1_DEF, ALR_HEADERS, [["FAKEMBI2026", ACO_ID]], bundle_suffix="_Q3")
    make_alr_folder(raw_dir, 1, ALR_HEADERS, [["FAKEMBI2027", ACO_ID]])
    _run_mssp(test_session, test_config)

    rows = _alr_rows(test_session)
    assert [r[0] for r in rows] == ["FAKEMBI2026", "FAKEMBI2027"]
    zipped = rows[0]
    assert not zipped[1].startswith("zip://") and "!" not in zipped[1]


def test_mssp_halr_folder_not_read_by_other_reports(test_session, test_config, raw_dir):
    """Only the ALR definitions look in Y*_ALR folders."""
    make_alr_folder(raw_dir, 1, ALR_HEADERS, [["FAKEMBI2027", ACO_ID]])
    make_mssp_zip(raw_dir, BEUR_DEF, BEUR_HEADERS, BEUR_ROWS)
    _run_mssp(test_session, test_config)

    count = test_session.connection.execute(
        "SELECT COUNT(*) FROM raw_data.BEUR_BENEFICIARY_EXPENDITURE_UTILIZATION_REPORT"
    ).fetchone()[0]
    assert count == len(BEUR_ROWS)


def test_mssp_halr_folder_incremental_skips_loaded_files(
    test_session, test_config, incremental_config, raw_dir
):
    """An incremental run does not reload a folder CSV already in the table."""
    make_alr_folder(raw_dir, 1, ALR_HEADERS, [["FAKEMBI2027", ACO_ID]])
    _run_mssp(test_session, test_config)

    exporter = DuckDBExporter(schema="raw_data", full_refresh=False)
    MSSPProcessor(test_session, exporter, incremental_config).run()

    assert len(_alr_rows(test_session)) == 1
