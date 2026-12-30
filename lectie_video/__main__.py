import argparse
import json
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QCoreApplication, QEvent
from audience_analysis.ai.visual_orientation import OrientationConfig
from audience_analysis.desktop import create_real_engine
from sesiune_video.readers import Readers
from .window import LessonWindow


def main():
    parser = argparse.ArgumentParser(description="Orientare pe durata lecției")
    parser.add_argument("--model", type=Path, default=Path("models/face_landmarker.task"))
    parser.add_argument("--orientation-config", type=Path, default=Path("configs/orientation_quick.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/ui-runs"))
    parser.add_argument("--engagement-model", type=Path)
    parser.add_argument("--check", action="store_true", help="Testează inițializarea fără a deschide surse")
    args = parser.parse_args()
    app = QApplication.instance() or QApplication(sys.argv[:1])
    config = OrientationConfig(**json.loads(args.orientation_config.read_text(encoding="utf-8-sig")))
    readers = Readers()
    engine, configure = create_real_engine(args.output_dir.resolve(), args.engagement_model,
                                           engine_options={"reader_factory": readers}, orientation_config=config)
    try:
        view = LessonWindow(engine, readers, configure_source=configure,
                         output_root=args.output_dir, model_path=args.model)
    except Exception:
        engine.shutdown()
        engine.ai_worker.wait(5000)
        raise
    engine.setParent(view)
    if args.check:
        from importlib.util import find_spec
        from audience_analysis.video.preprocessing import DEFAULT_DETECTOR_PATH
        print("OK · motor, interfață și configurare de orientare")
        missing = []
        if not args.model.is_file():
            missing.append(f"Lipsește modelul {args.model}. Folosește -Model cu calea corectă.")
        if not Path(DEFAULT_DETECTOR_PATH).is_file():
            missing.append(f"Lipsește detectorul {DEFAULT_DETECTOR_PATH}.")
        for module in ("cv2", "mediapipe"):
            if find_spec(module) is None:
                missing.append(f"Lipsește modulul {module} în {sys.executable}.")
        try:
            from PySide6.QtMultimedia import QWindowCapture, QMediaCaptureSession, QVideoSink
            print("OK · componentele Qt pentru captură sunt importabile. Captura live se testează separat.")
        except (ImportError, OSError, RuntimeError):
            print("Captură live indisponibilă. Poți folosi înregistrări.")
        for problem in missing:
            print(problem)
        view.close()
        engine.ai_worker.wait(5000)
        app.processEvents()
        view.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        return 1 if missing else 0
    view.show()
    result = app.exec()
    view.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    return result


if __name__ == "__main__":
    sys.exit(main())
