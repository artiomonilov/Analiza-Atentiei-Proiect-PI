"""Local research model/source/report bundle; excludes video, images and feature CSV."""
import argparse
import hashlib
from pathlib import Path
import zipfile

from audience_analysis.ai.feature_engagement.predictor import inspect_package


def main():
    parser=argparse.ArgumentParser();parser.add_argument("package");parser.add_argument("--out",required=True)
    parser.add_argument("--evidence",nargs="*",default=[]);args=parser.parse_args()
    package=Path(args.package);inspect_package(package)
    root=Path(__file__).resolve().parent.parent;output=Path(args.out)
    if output.resolve().is_relative_to(package.resolve()): raise ValueError("Bundle must be outside model directory")
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(package.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                if path.suffix.lower() in {".csv",".avi",".mp4",".png",".jpg",".task",".onnx"}:
                    raise ValueError("Raw media/data or external model asset cannot enter this bundle")
                archive.write(path,Path("model")/path.relative_to(package))
        for name in ["docs/ml/daisee-p2-feature-experiment.md","docs/ml/engagement-predictor-integration.md",
                     "tests/ai/test_feature_engagement.py","tests/video/test_daisee.py","tests/engine/test_engagement_features.py",
                     "scripts/verify_feature_engagement_reproduction.py","scripts/bundle_feature_engagement.py"]:
            archive.write(root/name,name)
        archive.write(root/"scripts/evaluate_feature_missingness.py","scripts/evaluate_feature_missingness.py")
        for name in args.evidence:
            path=Path(name)
            if path.suffix!=".json":raise ValueError("Evidence must be aggregate JSON")
            archive.write(path,Path("evidence")/path.name)
        archive.writestr("README.txt","DAiSEE engagement classification on P2 features; research/offline only.\n"
            "See docs/ml/daisee-p2-feature-experiment.md for actual results and reproduction.\n"
            "No raw videos/frames/feature CSV. External DAiSEE and pinned P2 model assets required for extraction.\n"
            "Inference requirements-lock covers tabular libraries; native extraction environment is recorded separately.\n"
            "Not a validated cognitive attention measurement. Live and UI disabled.\n"
            "Only load locally generated trusted joblib; checksums do not authenticate an unknown author.\n")
    with output.open("rb") as stream:digest=hashlib.file_digest(stream,"sha256").hexdigest()
    output.with_suffix(".zip.sha256").write_text(digest+"\n",encoding="ascii")
    print(output)


if __name__=="__main__":main()
