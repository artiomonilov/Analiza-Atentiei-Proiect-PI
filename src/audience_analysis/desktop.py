"""Composition root pentru P3 + P2 + geometrie; niciun dispozitiv pornit implicit."""
import json
from pathlib import Path
import sys


def create_real_engine(output_root, engagement_model=None, *, engine_options=None, orientation_config=None):
    from .ai.predictor import ModelUnavailableError, RealPredictor
    from .ai.package import validate_manifest
    from .calibration import CalibrationManager
    from .config import SequenceConfig
    from .engine.controller import EngineController
    from .engine.facial import FacialAnalysisSession, GeometryConfig
    from .ai.visual_orientation import OrientationConfig
    orientation_config = orientation_config or OrientationConfig()
    config, package = SequenceConfig(), None
    if engagement_model:
        try:
            package = Path(engagement_model)
            config = validate_manifest(json.loads((package / "manifest.json").read_text(encoding="utf-8")))
            from .video.sequences import SequenceBuilder
            SequenceBuilder(config)
        except (OSError, ValueError, TypeError, KeyError):
            package, config = None, SequenceConfig()
    def predictor_factory():
        if package is None: raise ModelUnavailableError("Pachet P1 indisponibil")
        return RealPredictor(package, config)
    settings = {}
    def configure(source, model, profile_path=None, *, auto_start=False):
        model = Path(model).resolve()
        if not model.is_file(): raise ValueError("Selectează modelul MediaPipe local .task")
        profile = json.loads(Path(profile_path).read_text(encoding="utf-8")) if profile_path else None
        if profile is not None: CalibrationManager.from_dict(profile)
        settings[source.source_id] = GeometryConfig(model, "D01", calibration=profile, output_dir=Path(output_root).resolve(),
                                                   orientation_config=orientation_config,
                                                   orientation_auto_calibrate=auto_start)
    configure.supports_guided = True
    configure.forget = lambda source_id: settings.pop(source_id, None)
    options = dict(engine_options or {})
    options.setdefault("geometry_factory", lambda source, run: FacialAnalysisSession(source, run, settings[source.source_id]))
    return EngineController(config, predictor_factory, demo=False, **options), configure


def launch(*, model_path=None, output_root=None, calibration_path=None, engagement_model=None, orientation_config_path=None):
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication
    from .ui.main_window import MainWindow
    app = QApplication.instance() or QApplication(sys.argv[:1])
    output_root = Path(output_root or "artifacts/ui-runs").resolve()
    from .ai.visual_orientation import OrientationConfig
    if orientation_config_path:
        options = json.loads(Path(orientation_config_path).read_text(encoding="utf-8-sig"))
        orientation_config = OrientationConfig(**options)
    else:
        orientation_config = OrientationConfig(guided_calibration=True)
    engine, configure = create_real_engine(output_root, engagement_model, orientation_config=orientation_config)
    window = MainWindow(engine, mode="real", configure_source=configure, output_root=output_root,
                        model_path=model_path, calibration_path=calibration_path)
    engine.setParent(window)
    window.show()
    result = app.exec()
    # Distruge obiectele Qt cât timp QApplication încă există. În special,
    # dashboardurile și conexiunile workerilor nu rămân pentru finalizarea Python.
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    return result
