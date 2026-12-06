"""Reports must preserve Unicode even with a legacy Windows code page."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from i2s import report, synth


def test_report_utf8_with_cp1250_default():
    def open_with_cp1250(path, mode="r", *, encoding="cp1250"):
        return open(path, mode, encoding=encoding)

    with TemporaryDirectory(prefix="i2s_report_") as tmp:
        case, _ = synth.make_case(Path(tmp) / "case", size=(72, 96), n_views="minimal", truth_vox=1 / 32)
        case.cfg["views"] = {}
        case.cfg["subject"] = "雕像"
        with np.load(case.p("synthetic_truth.npz")) as mesh:
            case.save_mesh(mesh["verts"], mesh["faces"])
        Path(case.p("acceptance.json")).write_text(
            '{"note": "雕像", "photo": {"iou_min": 0.5}}', encoding="utf-8"
        )

        with patch.object(report, "open", open_with_cp1250, create=True):
            report.build(case, log=lambda *args: None)

        markdown = Path(case.p("out", "REPORT.md")).read_text(encoding="utf-8")
        page = Path(case.p("out", "index.html")).read_text(encoding="utf-8")
        metrics = json.loads(Path(case.p("checks", "metrics_report.json")).read_text(encoding="utf-8"))
        assert "雕像" in markdown and "雕像" in page
        assert "photo iou" in markdown and "photo iou" in page
        assert metrics["final"]["front"]["iou"] >= 0.5
