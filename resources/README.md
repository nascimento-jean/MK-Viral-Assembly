# Bundled references

Reference genomes, GFF3 annotations and primer schemes used by the default
virus catalog, `assets/virus_catalog.tsv`. They ship with the project and with
the Windows and Ubuntu installers, so the Mixed mode works right after
installation without editing the catalog.

The catalog points to these files with paths relative to its own folder
(`../resources/DENV1.fasta`). `bin/make_samplesheet.py` turns them into full
paths on each computer, so nothing has to be changed after installing, cloning
or moving the MK-Viral-Assembly folder.

| Catalog key | Reference FASTA | Sequence name(s) | GFF3 | Primer BED | Nextclade dataset |
|---|---|---|---|---|---|
| `chikv` | `CHIKV.fasta` | NC_004162.2 | `CHIKV.gff3` | `chikv.bed` | `chikv` |
| `denv1` | `DENV1.fasta` | NC_001477.1 | `DENV1.gff3` | `denv_1_primers.bed` | `denv1` |
| `denv2` | `DENV2.fasta` | NC_001474.2 | `DENV2.gff3` | `denv_2_primers.bed` | `denv2` |
| `denv3` | `DENV3.fasta` | NC_001475.2 | `DENV3.gff3` | `denv_3_primers.bed` | `denv3` |
| `denv4` | `DENV4.fasta` | NC_002640.1 | `DENV4.gff3` | `denv_4_primers.bed` | `denv4` |
| `orov` | `OROV.fasta` | OL689334.1 (L), OL689333.1 (M), OL689332.1 (S) | `OROV.gff3` | `OROV.bed` | `orov` |
| `sarscov2` | `COV2.fasta` | MN908947.3 (Wuhan-Hu-1) | `COV2.gff3` | `SARS-CoV-2_artic_5.4.2.bed` | `sarscov2` |
| `rsva` | `RSVA.reference.fasta` | RSVA | `RSVA_reference.gff3` | `RSVA.primer.bed` | `rsv-a` |
| `rsvb` | `RSVB.reference.fasta` | RSVB | `RSVB_reference.gff3` | `RSVB.primer.bed` | `rsv-b` |

The sequence names in each BED and GFF3 match the FASTA header, which iVar,
SnpEff and the amplicon coverage report require.

## Sources

- Reference genomes: NCBI RefSeq/GenBank accessions listed above. The RSV A
  and RSV B references carry the internal names `RSVA` and `RSVB`; their
  source accession was not recorded in the original reference set.
- SARS-CoV-2 primers: ARTIC Network scheme v5.4.2.
- CHIKV, DENV 1-4, OROV and RSV primers: public schemes from the CGLAB
  reference set.

## Changes from the original CGLAB files

- `denv_1_primers.bed`: sequence name `NC_001477` changed to `NC_001477.1`
  to match `DENV1.fasta`, and `DENV1_11_LEFT` moved from 6784-6811 to
  6783-6813 so it covers the full 30-nt primer.
- `RSVA.primer.bed` and `RSVB.primer.bed`: Windows line endings (CRLF)
  converted to Unix line endings, so the strand column reads `+`/`-` instead
  of `+\r`/`-\r`.
- `OROV.fasta`, `OROV.gff3` and `OROV.bed` are the combined L, M and S files
  from the original `OROV_combined` folder.

## Using other files

To use another primer kit or reference for one run, fill the Primer BED,
GFF3 or reference fields in Single mode, or pass `--primer_bed`, `--gff` and
`--reference` on the command line. To change the default for a virus, edit its
line in `assets/virus_catalog.tsv`; full paths are accepted as well as
relative ones. Keep a copy of an edited catalog outside the program folder,
because reinstalling or updating the application replaces it.
