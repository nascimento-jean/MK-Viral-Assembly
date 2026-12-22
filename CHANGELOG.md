# Changelog

All notable changes to MK-Viral-Assembly are recorded here. Changes under
**Unreleased** remain local until they pass command-line and WebTool validation.

## Unreleased

- Bundled references: `resources/` now ships the reference genomes, GFF3 files
  and primer schemes of the nine viruses in `assets/virus_catalog.tsv` (CHIKV,
  DENV 1-4, OROV, SARS-CoV-2 with ARTIC 5.4.2, RSV A and RSV B), so the Mixed
  mode works right after installation. The catalog uses paths relative to its
  own folder (`../resources/...`), which `bin/make_samplesheet.py` resolves on
  each computer; full paths still work. A virus whose reference, GFF3 or BED
  file does not exist is now skipped with a warning instead of failing later
  in the pipeline. The DENV1 BED uses the `NC_001477.1` sequence name and the
  full 30-nt `DENV1_11_LEFT` primer, and the RSV BEDs use Unix line endings.
- Portuguese tutorial (`Tutorial_MK-Viral-Assembly_PT-BR.pdf`): rebuilt from a
  versioned generator, `docs/tutorial/build_tutorial_pt_br.py`. Adds a chapter
  on the virus catalog (`assets/virus_catalog.tsv`), the optional Primer BED and
  GFF3 fields of the Single mode, the `sample_type` column and single-end rows
  in samplesheets, SnpEff/SnpSift, the full Nextclade alias list, the result
  folder layout and new troubleshooting entries.
- WebTool `start-local.sh`: fall back to a globally installed Node.js and npm
  on `PATH` (version 22.13.0 or newer, as required by `package.json`) when no
  `mkva-webtool` conda environment is found, and report an incompatible global
  version explicitly. The Nextflow environment is now located independently of
  where Node.js comes from, with a final fallback to `nextflow` on `PATH`.
- Windows launcher: prefer the managed installation (`.mkva-managed-install`)
  when locating the project in WSL, and stop picking up copies on Windows
  drives such as `/mnt/d/MK-Viral-Assembly`. An old extracted release there
  could shadow the managed installation and fail with "Node.js da webtool não
  encontrado". A previously saved project outside the Linux home folder is
  ignored unless it is a managed installation.
- Windows and Ubuntu installers: when `get.nf-test.com` cannot be reached (for
  example, an institutional DNS that does not resolve it), download the same
  nf-test release archive directly from GitHub (`askimed/nf-test`) and install
  it with the same layout, instead of aborting the first-launch preparation.

## 1.2.5 - 2026-10-06

- Separate the minimum read length, consensus frequency and variant frequency
  parameters (`--trim_min_len`, `--consensus_min_freq`, `--variant_min_freq`).
- Require Nextflow 24.04 or newer, matching the `resourceLimits` configuration.
- Report BLAST failures explicitly instead of silently producing an empty table.
- Follow Nextflow-staged consensus symlinks so BLAST receives every generated
  consensus in single-virus and mixed-virus runs.
- Match segmented consensus sequences to depth records by contig name.
- Support single-end Illumina rows in samplesheets and an explicit
  `sample_type` column for controls.
- Build each BWA reference index once per run and reuse it across samples.
- Add VCF output, amplicon coverage/dropout summaries and generic coding-region
  integrity checks when a GFF3 is available.
- Match versioned and unversioned accessions, such as `NC_001477.1` and
  `NC_001477`, when calculating amplicon coverage, while preserving exact and
  unambiguous contig matching.
- Add a machine-readable parameter schema and regression tests for the new
  outputs and mixed-virus metadata matching.
- Simplify `metadata_<virus>.xlsx` by removing the empty typing provenance and
  alert columns, and populate `Nome da Sequencia` with the exact GISAID `Virus name`.
