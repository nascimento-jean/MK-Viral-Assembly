import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "make_samplesheet.py"
CATALOG = ROOT / "assets" / "virus_catalog.tsv"
HEADER = "virus\treference\tgff\tbed_file\tnextclade_dataset\n"


def make_run(parent, viruses):
    for virus in viruses:
        folder = parent / virus
        folder.mkdir(parents=True)
        (folder / f"{virus}01_R1.fastq.gz").write_bytes(b"")
        (folder / f"{virus}01_R2.fastq.gz").write_bytes(b"")


def build(parent, catalog, output):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--parent", str(parent),
         "--catalog", str(catalog), "--out", str(output)],
        capture_output=True, text=True, check=False,
    )


def read_rows(output):
    with output.open(newline="", encoding="utf-8") as handle:
        return {row["virus"]: row for row in csv.DictReader(handle)}


class ShippedCatalogTests(unittest.TestCase):
    def test_every_catalog_file_is_bundled(self):
        rows = [line.split("\t") for line in CATALOG.read_text(encoding="utf-8").splitlines()
                if line and not line.startswith("#")][1:]
        self.assertEqual(len(rows), 9)
        for row in rows:
            for value in row[1:4]:
                self.assertTrue(value.startswith("../resources/"), value)
                self.assertTrue((CATALOG.parent / value).is_file(), value)

    def test_bundled_bed_and_gff_names_match_reference(self):
        rows = [line.split("\t") for line in CATALOG.read_text(encoding="utf-8").splitlines()
                if line and not line.startswith("#")][1:]
        for virus, reference, gff, bed, _ in rows:
            fasta = (CATALOG.parent / reference).read_text(encoding="utf-8")
            names = {line[1:].split()[0] for line in fasta.splitlines() if line.startswith(">")}
            bed_lines = (CATALOG.parent / bed).read_text(encoding="utf-8").splitlines()
            gff_lines = (CATALOG.parent / gff).read_text(encoding="utf-8").splitlines()
            self.assertTrue(all("\r" not in line for line in bed_lines), virus)
            self.assertTrue({line.split("\t")[0] for line in bed_lines if line.strip()} <= names, virus)
            self.assertTrue({line.split("\t")[0] for line in gff_lines
                             if line.strip() and not line.startswith("#")} <= names, virus)


class RelativePathTests(unittest.TestCase):
    def test_shipped_catalog_resolves_to_bundled_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_run(root / "run", ["denv1", "orov"])
            output = root / "samplesheet.csv"

            result = build(root / "run", CATALOG, output)

            self.assertEqual(result.returncode, 0, result.stderr)
            rows = read_rows(output)
            resources = ROOT / "resources"
            self.assertEqual(rows["denv1"]["reference"], str(resources / "DENV1.fasta"))
            self.assertEqual(rows["denv1"]["gff"], str(resources / "DENV1.gff3"))
            self.assertEqual(rows["orov"]["bed_file"], str(resources / "OROV.bed"))
            self.assertEqual(rows["orov"]["nextclade_dataset"], "orov")

    def test_relative_paths_are_read_from_the_catalog_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "lab" / "refs").mkdir(parents=True)
            (root / "lab" / "refs" / "zika.fasta").write_text(">KU501215.1\nACGT\n", encoding="utf-8")
            catalog = root / "lab" / "my_catalog.tsv"
            catalog.write_text(HEADER + "zika\trefs/zika.fasta\t\t\tzika\n", encoding="utf-8")
            make_run(root / "run", ["zika"])
            output = root / "samplesheet.csv"

            result = build(root / "run", catalog, output)

            self.assertEqual(result.returncode, 0, result.stderr)
            row = read_rows(output)["zika"]
            self.assertEqual(row["reference"], str(root / "lab" / "refs" / "zika.fasta"))
            self.assertEqual(row["gff"], "")
            self.assertEqual(row["bed_file"], "")

    def test_absolute_paths_are_kept(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reference = root / "abs" / "yfv.fasta"
            reference.parent.mkdir()
            reference.write_text(">NC_002031.1\nACGT\n", encoding="utf-8")
            catalog = root / "catalog.tsv"
            catalog.write_text(HEADER + f"yfv\t{reference}\t\t\tyfv\n", encoding="utf-8")
            make_run(root / "run", ["yfv"])
            output = root / "samplesheet.csv"

            result = build(root / "run", catalog, output)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(read_rows(output)["yfv"]["reference"], str(reference))


class MissingFileTests(unittest.TestCase):
    def test_virus_with_missing_file_is_skipped_with_warning(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "refs").mkdir()
            (root / "refs" / "a.fasta").write_text(">A\nACGT\n", encoding="utf-8")
            catalog = root / "catalog.tsv"
            catalog.write_text(
                HEADER
                + "virusa\trefs/a.fasta\t\t\t\n"
                + "virusb\trefs/a.fasta\t\trefs/missing.bed\t\n",
                encoding="utf-8",
            )
            make_run(root / "run", ["virusa", "virusb"])
            output = root / "samplesheet.csv"

            result = build(root / "run", catalog, output)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set(read_rows(output)), {"virusa"})
            self.assertIn("skip 'virusb': file not found", result.stderr)
            self.assertIn(str(root / "refs" / "missing.bed"), result.stderr)

    def test_fails_clearly_when_every_virus_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            catalog = root / "catalog.tsv"
            catalog.write_text(HEADER + "virusa\t/nowhere/a.fasta\t\t\t\n", encoding="utf-8")
            make_run(root / "run", ["virusa"])

            result = build(root / "run", catalog, root / "samplesheet.csv")

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no samples could be added", result.stderr)
            self.assertIn("reference: /nowhere/a.fasta", result.stderr)


if __name__ == "__main__":
    unittest.main()
