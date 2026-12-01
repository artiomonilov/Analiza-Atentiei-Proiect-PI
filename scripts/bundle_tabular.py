"""Bundle the verified local package, reports and tests. No raw data included."""
import argparse
import hashlib
from pathlib import Path
import zipfile

from audience_analysis.ai.tabular.predictor import inspect_package


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package")
    parser.add_argument("--out", required=True)
    parser.add_argument("--evidence", nargs="*", default=[])
    args = parser.parse_args()
    package = Path(args.package)
    inspect_package(package)
    root = Path(__file__).resolve().parent.parent
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(package.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                archive.write(path, Path("model") / path.relative_to(package))
        for path in [*sorted((root / "docs" / "ml").glob("*.md")), root / "tests/ai/test_tabular.py",
                     root / "scripts/verify_tabular_reproduction.py", root / "scripts/bundle_tabular.py"]:
            archive.write(path, path.relative_to(root))
        for name in args.evidence:
            path = Path(name)
            if path.suffix != ".json":
                raise ValueError("Only aggregate JSON reports may be included as evidence")
            archive.write(path, Path("evidence") / path.name)
        archive.writestr("README.txt", "Offline Mendeley V3 dataset-label classifier. See docs/ml/experiment-v3.md.\n"
                          "No raw dataset. No UI activation. Not a cognitive attention measurement.\n"
                          "Use model/source as PYTHONPATH to reproduce the snapshotted pipeline.\n"
                          "Only load locally generated trusted joblib; hashes do not establish trust.\n")
    with output.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    output.with_suffix(".zip.sha256").write_text(digest + "\n", encoding="ascii")
    print(output)


if __name__ == "__main__":
    main()
