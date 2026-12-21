# Changelog

All notable changes to `cms_mssp_pipeline` are recorded here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.6.0] - 2026-12-20

This release is required for cms_mssp_connector v1.2.0, which reads the
PY2027 initial assignment list report through cms_alr_connector v1.3.0 and
runs medicare_cclf_connector v1.0.4. The workbook contract stays at 1.3.0.
Release the two together.

### Added

- The PY2027 assignment list report (ALR) loads into the existing `AALR*`
  tables. From PY2027 the HASSGN bundle holds the table CSVs in a plain
  folder, `Y<yyyy>_ALR/HALR.<ACO>.Y<yyyy>_1-<n>.csv`, where earlier years
  had a nested zip. `mssp-process` reads those CSVs from any `Y*_ALR/`
  folder under a year and code directory, beside the zipped ALRs.
  `FILE_NAME` is the CSV's own name and `DIRECTORY_NAME` the folder's path,
  so cms_alr_connector must recognise the `HALR.<ACO>.Y<yyyy>` name.

### Fixed

- `mssp-download` also requests next calendar year. CMS posts a performance
  year's initial assignment bundle (`HASSGN`, code 129) under that year in
  the December before it starts, and the download stopped at the current
  year, so the bundle was not picked up until January 1. A year CMS has not
  opened yet lists the usual file types with no files in them, so the extra
  year adds one `--list` and one `--view` per file type to each run.

### Changed

- The vendored CCLF source contract moves to medicare_cclf_connector
  v1.0.4, at `contracts/medicare_cclf_connector/v1.0.4/_sources.yml`. Its
  `models/_sources.yml` is unchanged from v1.0.3.

### Security

- **Breaking for installs on older Python:** the pipeline now requires
  Python 3.11.5 or later (was 3.10). The runtime image already ships 3.11,
  so images are unaffected. The patched `filelock` needs
  snowflake-connector-python 4.8.1, which needs Python 3.11, and the patched
  `soupsieve` needs 3.11.5. CI's `test` job now runs on 3.11 only.
- The locked dependencies move to releases that fix every published critical,
  high and medium advisory against them: certifi 2026.11.20, cryptography
  51.0.1, filelock 4.6.1, idna 3.22, lxml 6.2.1, oauthlib 4.0.1, pyasn1
  0.6.5, pyjwt 2.15.1, pytest 9.2.0, redshift-connector 2.2.0, setuptools
  84.2.1, snowflake-connector-python 4.8.1, soupsieve 4.1.5, thrift 0.25.0,
  urllib3 2.8.1 and werkzeug 3.1.9. databricks-sql-connector moves to
  4.11.0, the first release that allows the patched thrift and oauthlib.
- The `snowflake` extra (and `all`) now declare
  `snowflake-connector-python>=4.8.1,<5`. Driver 5.x is a rewrite and waits
  for a live Snowflake run.

## [0.5.0] - 2026-11-25

This release is required for cms_mssp_connector v1.1.0, which reads the
STLMT tables at workbook contract 1.3.0 and runs medicare_cclf_connector
v1.0.3 through cms_alr_connector v1.2.0. Release the two together.

### Added

- **Breaking for STLMT readers:** the settlement workbook loads in its real
  layout (TUVA-167), checked against a real PY2025 workbook. The STLMT tables
  gain three grammar columns, `BLOCK_LABEL`, `ROW_KIND` (`CODE`, `DETAIL`,
  `TOTAL`) and `COLUMN_CODE`, and the workbook contract moves to 1.3.0 with
  a new `stlmt_cell_grain` schema for them. Table 3 loads, with all of
  `[A]`-`[UU]` (it failed with "No header row found"). Table A1's letters,
  which label its columns, are in `COLUMN_CODE` with clean labels, one row
  per enrollment type plus `Weighted Average`. Table 2 drops its sub-header
  text and marks its `[A]` total row `TOTAL`. Table A2's two blocks are
  labelled and its repeated header is gone. Table A4 is a grid that keeps its
  column A. Excel's `Column1` spacer columns and U+200B in labels are gone,
  and Table 1B's blank lettered rows load with NULL cells. cms_mssp_connector's
  settlement models need rebuilding on this shape (TUVA-168). The STLMT
  tables have not been released, so there is no upgrade step, and the
  contract takes a minor bump rather than a major one: no released relation
  changes shape.

- The final settlement (financial reconciliation) workbook,
  `P.{ACO}.ACO.STLMT.Y{PY}.D…T….xlsx`, now loads (TUVA-158). Its `Table *`
  sheets and `Parameters` tab become thirteen new cell-grain tables:
  `STLMT_TABLE_1`, `_1A`, `_1B`, `_1C`, `_2`, `_3`, `_A1` through `_A6`, and
  `STLMT_PARAMETERS`. `Cover`, `TOC` and `Glossary` are skipped. Every row
  carries `PERFORMANCE_YEAR`, the settlement `SUBMISSION_ID` and
  `IS_EMBARGOED`; `PERIOD` is `Y<performance year>`. The embargoed and
  unembargoed copies both load, and a reader prefers `IS_EMBARGOED = FALSE`.
  `STLMT_TABLE_A6` (ACPT) is optional. The workbook contract moves to 1.2.0
  and declares thirty-three relations. The processor shares the
  `MSSP_PROCESS_BATCH_SIZE_EXPU` knob. New tables need no upgrade step.

- Workbook tables carry `IS_EMBARGOED` (BOOLEAN), and the workbook contract
  moves to 1.1.0 (TUVA-154). It is set only on rows from a final settlement
  (STLMT) bundle: `TRUE` for the embargoed delivery (`T0000000`), `FALSE` for
  the unembargoed one (`T1111111`). Any other stamp falls back to the
  Embargoed/Unembargoed FinRec notice file in the bundle, else NULL. Both
  copies load as separate submissions. Every other row is NULL.

### Changed

- The vendored CCLF source contract moves to medicare_cclf_connector
  v1.0.3, at `contracts/medicare_cclf_connector/v1.0.3/_sources.yml`. Its
  `models/_sources.yml` is unchanged from v1.0.2.
- Tests only: the synthetic e2e delivery now matches cms_mssp_connector's
  integration seeds (TUVA-165). Its BNMRK, AEXPU and QEXPU workbooks are
  rendered from a copy of the connector's workbook seeds
  (`tests/e2e/fixtures/workbooks/`) for the connector's ACO `A0000`, and a
  new test checks that the processors parse them back into exactly those
  rows, so the connector's `scripts/dbt-pipeline-e2e` can build its
  benchmark facts on pipeline output. The STLMT test workbook's values
  were made to agree across Tables 2, 3 and A1, with Table A1's BY3 scores
  taken from the BNMRK fixture. TUVA-167 then rebuilt that workbook in the
  real CMS layout, keeping those values (see Added). No output table changes.

- **Breaking:** files in a final settlement (STLMT) bundle get their own
  `SUBMISSION_ID`: `STLMT.` plus the bundle directory's stamp, for example
  `STLMT.D259999.T1111111` (TUVA-154). Benchmark and quarterly
  `SUBMISSION_ID`s are unchanged. This covers every workbook the BNMRK,
  AEXPU and QEXPU processors read; no other processor carries a
  `SUBMISSION_ID`. To upgrade, run the BNMRK, AEXPU and QEXPU tables once
  with full refresh (or drop them). An incremental run does not reload files it has already
  loaded, so earlier settlement rows keep the old `SUBMISSION_ID`, and the
  DuckDB and Parquet exporters cannot append the new column to an existing
  table. Snowflake appends by column name and would silently drop it.

### Fixed

- Sheet discovery could silently miss a sheet (TUVA-167). It read the whole
  workbook in one `read_sheets()` call, which skips as many leading rows on
  every later sheet as the first sheet's content starts below row 1. A sheet
  no taller than that vanished, and its table loaded 0 rows with only a "No
  sheet matching" line. On a real settlement workbook that was Tables 1C, A1
  and A5. Discovery now uses `analyze_sheets()`, which reads no cell data.
  Checked on 28 real BNMRK, QEXPU and AEXPU workbooks: only the `TOC` sheet,
  which no table reads, was ever missed, so no loaded table lost data, and
  their output is unchanged.

- A missing sheet is an error unless it is optional (TUVA-167). Only
  `BNMRK_TABLE_6`, `AEXPU_TABLE_1A`, `AEXPU_TABLE_4A` and `STLMT_TABLE_A6`
  may be absent, as before; a workbook missing any other sheet now fails
  that table, and so the run, instead of loading 0 rows silently.

- A settlement AEXPU whose stamp matched a benchmark delivery for the same
  performance year joined that benchmark submission (TUVA-154). The
  submission then held four workbooks, and cms_mssp_connector labelled them
  BY0–BY3, failing its `accepted_values` test on `BENCHMARK_YEAR_LABEL`. The
  benchmark submission now holds only its three benchmark years.

## [0.4.0] - 2026-11-16

This release is required for cms_mssp_connector v1.0.0, which runs
medicare_cclf_connector v1.0.2 through cms_alr_connector v1.1.1. Release
the two together.

### Changed

- **Breaking:** CCLFA and CCLFB are written as `parta_demo_codes` and
  `partb_demo_codes`, the raw tables medicare_cclf_connector v1.0.0 reads
  (TUVA-125). They were `claims_benefit_enhancement_and_demonstration_code_file_cclfa`
  and `cclfb_claims_benefit_enhancement_and_demonstration_code_file_cclfb`.
  Anything that reads the old names must move to the new ones. The first run
  after upgrading loads every CCLFA/CCLFB file in the file store into the new
  tables, incremental mode included, because the new tables start empty. The
  old tables are left in place and are no longer updated; drop them once
  nothing reads them.
- The raw CCLF tables are checked against medicare_cclf_connector v1.0.2's
  `models/_sources.yml`, vendored at
  `contracts/medicare_cclf_connector/v1.0.2/_sources.yml` (unchanged from
  v1.0.0): the CCLF file
  definitions in the `test` job, the tables `mssp-process` writes in the e2e
  job. A new injected e2e fault, `cclf-source-drift`, must be caught at
  `conformance`. See `docs/ci.md`, and README, *Releases*, for when to refresh
  the vendored copy.

### Fixed

- Zip extraction streams each archive member to disk in bounded chunks
  (TUVA-146). It read every member whole, so peak memory matched the largest
  member, and a CCLF claim-line member over 2 GB OOM-killed the download task
  (exit 137). Nothing was uploaded and `state.json` did not advance, so every
  later run failed the same way. Introduced by the archive hardening in v0.2.0.
- **Breaking:** CCLFB is parsed at its IP v43 layout: 21 fields in a
  128-character record (TUVA-125). The definition was a copy of the CCLFA
  layout (33 fields, 324 characters), so every column after
  `CLM_DEMO_5TH_NUM` was misparsed. `partb_demo_codes` now has
  `CLM_LINE_NGACO_*` switch columns, 15-character `CLM_PBP_INCLSN_AMT` /
  `CLM_PBP_RDCTN_AMT`, then `CLM_NGACO_CMG_WVR_SW`, `CLM_MDCR_DDCTBL_AMT`,
  `CLM_SQSTRTN_RDCTN_AMT` and `CLM_LINE_CARR_HPSA_SCRCTY_CD`. The thirteen
  CCLFA-only columns it used to carry are gone.

## [0.3.0] - 2026-10-08

### Added

- Synthetic end-to-end CI job (`e2e`, not a required check): a fake CMS
  delivery runs through `mssp-process` (Parquet) into DuckDB, checked against
  the workbook contract, with the staged plan driven through the sequencer and
  a fake ECS client; injected exporter and gate faults must be caught
  (TUVA-70). See `docs/ci.md`.
- Tag-triggered release workflow (`.github/workflows/release.yml`, TUVA-68).
  A `v*` tag on `main` whose version matches `pyproject.toml` and has a
  CHANGELOG section is built for every backend variant, the default variant is
  rebuilt on a second runner and must reproduce the same digests, and a GitHub
  pre-release is created with the CHANGELOG section, the workbook contract
  version, the recorded config and manifest digests per `MSSP_OUTPUT_TYPE`, and
  the release metadata. No image is pushed anywhere; clients build their own.
  The digests are Tuva's reproducibility record, not a client check (README,
  *Releases*). Any trigger other than a tag push is a dry run.
- `docs/client-release-consumption.md` and
  `scripts/check-release-conformance.sh` (TUVA-69): how a client fork consumes
  a release (merge the tag through `upstream-sync/*`, prove with git that the
  commit contains the tag and differs only in the client overlay, deploy the
  fork's own build, run the dev sequence, post evidence in a
  `Validate vX.Y.Z (<client>)` issue), when the maintainer promotes the
  pre-release, and what "validated" does and does not mean.

### Changed

- The image build moved from `scripts/build-and-push-image.sh` into
  `scripts/build-image.sh`, which the push script and the release workflow both
  call. Builds now set `SOURCE_DATE_EPOCH` to the commit time, rewrite layer
  timestamps to it, and turn off provenance and SBOM attestations, so the pushed
  image is a single manifest rather than an index with attestations.
  `build-and-push-image.sh` fails if the digest ECR reports differs from the one
  buildx pushed. Needs BuildKit 0.13 or newer.
- The Dockerfile drops files that record install times (apt and dpkg logs, the
  ldconfig cache, uv's cache, the project's `uv_cache.json`). The image no
  longer carries a uv cache under `/root/.cache/uv`.

## [0.2.0] - 2026-09-04

First formal release of the converged baseline. Validated end to end in a
client dev and prod deployment on 2026-09-03/04.

### Added

- Fail-closed input and source-discovery spine. Every value the pipeline
  splices into a filesystem path or a DuckDB glob (the ACO id and the file
  store) is validated before use; a malformed identifier or a source URI with
  an unknown scheme, query string, fragment, traversal segment, or glob
  operator fails the run instead of silently broadening a glob. The effective
  ACO id and file store are resolved once and shared by the download and
  processing sides. Workbook discovery distinguishes an empty prefix from an
  unlistable one and raises `SourceDiscoveryError` on a listing failure.
- Workbook export contract v1 (`contracts/workbook/v1.json`): the versioned,
  machine-readable description of the twenty BNMRK, AEXPU, and QEXPU cell-grain
  relations, their shared schema, delivery cadence, and optional-sheet
  behavior, with conformance tests that run every relation from synthetic
  fixtures and check it column for column against the contract (TUVA-24).
- Append-only run evidence (`mssp_pipeline/evidence/`): a neutral record graph
  (run started, stage attempted, stage reused, prerequisite checked, stage
  blocked, metric observed, artifact observed) written through an
  `EvidenceSink` to an atomic JSONL log. The run manifest is now a projection
  over the evidence stream rather than the authority for what happened, with
  the public API and on-disk shape unchanged.
- Hardened runtime image and release provenance. The base image is pinned by
  digest, dependencies are installed frozen from the committed `uv.lock`, the
  runtime runs as a non-root user, and the bundled CMS ACO-MS CLI is verified
  against `release/cms-binaries.sha256`. Source commit, release id, and
  dependency checksum are baked into build args, environment, and OCI labels;
  `scripts/build-and-push-image.sh` requires a clean checkout and an
  immutable registry and records the pushed `repository@sha256` digest in
  release metadata, which `scripts/verify_release_metadata.py` proves against
  the checkout. Secret scanning configuration is included.
- Parameterized Terraform substrate: a remote-state bootstrap module with S3
  native locking and a non-personal deployment role; foundation hardening
  (optional managed data bucket, immutable scan-on-push ECR repositories,
  least-privilege readiness IAM, configurable log retention, an allowed-account
  guard); immutable image tokens in the ECS task definitions with a
  non-essential readiness-gates sidecar; and a deploy engine that binds exactly
  the registered task revisions and requires a `repository@sha256` image. A
  genericity test proves no client identity is present in the tracked
  substrate.
- Per-stage task-definition rendering (`scripts/render_taskdefs.py`): every
  `taskdef-*.json` template in `infra/aws/ecs/` is discovered, rendered from
  one placeholder map (per-stage role ARNs, connector image, Snowflake
  environment and secrets, per-environment database and query tag), registered
  by family, and fails closed on any unresolved placeholder (TUVA-41).
- Sequencer engine and primitives (TUVA-44). `mssp-sequence` runs an ordered
  plan of ECS stages, gating each on the run lease (`lease.py`), the named
  readiness policy (`readiness.py`), exact image and task-revision identity
  (`release_identity.py`), and, where declared, the output contract
  (`output_contract.py`), halting on the first failure. Seams for the ECS
  client, lease backend, and readiness and output sources allow cloud-free
  testing. Fencing tokens order across runs so a stale redrive cannot out-fence
  a fresher run, a stage that pins neither image nor task revision is rejected
  at plan validation, and a launch failure halts the sequence cleanly.
- DynamoDB lease backend (`mssp_pipeline/lease_backends.py`) implementing the
  sequencer's lease protocol with conditional writes, plus a reusable
  Terraform module (`infra/terraform/aws/modules/lease-table`) for the lock
  table (TUVA-49).
- Readiness gates injected from SSM (TUVA-52). The readiness-gates sidecar
  reads each gate as an ECS secret whose `valueFrom` is the foundation's SSM
  parameter ARN, resolved by the render engine from region and account; task
  execution roles are granted `ssm:GetParameters` on exactly those parameters;
  and the render refuses any template whose readiness container does not carry
  the gate secrets or that asserts a gate as a plain environment value.
- `information_schema` output source and Snowflake session seam (TUVA-53).
  `InformationSchemaOutputSource` reads a warehouse's `information_schema.tables`
  and reports the produced placement for the outputs a stage's contract names.
  The Snowflake connection and private-key loading are extracted into
  `mssp_pipeline.processing.snowflake_session` so an overlay reuses the
  exporter's credential path.
- Sequencer overlay-fetch shim (`mssp_pipeline.sequencer_overlay`) that
  materializes a client plan overlay from an object-store prefix at task start
  and hands over to the sequencer, failing closed on a missing URI, an overlay
  with no `sequencer/` directory, or any key that would escape the destination
  (TUVA-61).

### Changed

- Client-run scripts (`deploy-and-smoke-client.sh`,
  `run-client-process-task.sh`) take a release id, hand the digest recorded in
  its release metadata to the deploy engine, and run the exact task revision
  recorded at register time; a mutable image, a bare family ARN, or a digest
  that differs from the recorded revision fails closed (TUVA-39).
- The sequencer waits for a stage on a generous, environment-tunable budget
  (`MSSP_TASK_WAIT_DELAY_SECONDS`, `MSSP_TASK_WAIT_MAX_ATTEMPTS`; default two
  hours per stage) instead of the ten-minute default ECS waiter.
- The genericity guard scans git-tracked files rather than the working tree, so
  untracked build output cannot fail it (TUVA-42). `AGENTS.md` now states that
  `uv.lock` is committed and must be regenerated when dependencies change
  (TUVA-50).
- Deployment documentation (container contract, IAM minimum policies, client
  example) describes the readiness secrets and the digest-bound deploy flow.

### Removed

- Mutable `:latest` image tags and latest-revision task family discovery from
  the deploy path; every image reference is a `repository@sha256` digest and
  every task an exact revision.
- DynamoDB state locking for Terraform remote state, replaced by S3 native
  locking in the bootstrap module.

### Fixed

- The Snowflake exporter creates table columns in UPPERCASE so the connector's
  unquoted model references resolve; previously a freshly recreated table
  carried case-sensitive lowercase columns inferred from the staged Parquet.
- MCQM archive listing fails closed: an unlistable inner zip-content glob raises
  `SourceDiscoveryError` instead of being read as an empty delivery, and one
  empty archive no longer hides the members of the others (TUVA-38).
- Output-backend augmentation lands on the essential workload container rather
  than whichever container is first in the template, so the Snowflake
  environment and key secrets reach the runtime and not the readiness sidecar
  (TUVA-47).
- A sequencer stage succeeds only when every container in the task exited 0;
  a failed workload can no longer be masked by the sidecar's exit code.
- The CMS binary checksum manifest lists only the Linux CLI that ships in the
  image, so the in-container verification no longer fails on the excluded
  macOS binary.

[Unreleased]: https://github.com/tuva-health/cms_mssp_pipeline/compare/v0.5.0...HEAD
[0.5.0]: https://github.com/tuva-health/cms_mssp_pipeline/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/tuva-health/cms_mssp_pipeline/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/tuva-health/cms_mssp_pipeline/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/tuva-health/cms_mssp_pipeline/releases/tag/v0.2.0
