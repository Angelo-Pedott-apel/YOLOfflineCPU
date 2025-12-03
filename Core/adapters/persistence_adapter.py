# persistence.py
"""Módulo de persistência: fluxos por-imagem e agregação de batch.

Fluxos:
 - save_image_detections(...) -> salva um JSON por imagem com contagem por classe e lista de bboxes.
 - aggregate_batch_from_jsons(...) -> agrega vários JSONs por-imagem e gera resumo do batch.

Regras:
 - Usa apenas stdlib (json, csv, pathlib, logging).
 - Escrita atômica.
 - Não salva imagens.
 - Salva caminhos absolutos das imagens.
"""

from __future__ import annotations
import json
import csv
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import logging
from collections import defaultdict
from Core.orchestrator_module.Interfaces import PersistenceInterface
from Core.app_types.yolo_models import Detection

# --- Config logger ----------------------------------------------------------
logger = logging.getLogger(__name__)
if not logger.handlers:
    # Basic configuration (the application may reconfigure)
    handler = logging.StreamHandler()
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    handler.setFormatter(logging.Formatter(fmt))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

# --- Exceptions -------------------------------------------------------------
class PersistenceError(Exception):
    """Base for persistence errors."""
    pass

class FileWriteError(PersistenceError):
    pass

class FileReadError(PersistenceError):
    pass

# --- Helpers ---------------------------------------------------------------
def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _safe_mkdir(path: Path) -> None:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        raise FileWriteError(f"Unable to create directory {path}: {e}") from e

def _atomic_write_json(path: Path, data: Any, *, indent: int = 2, ensure_ascii: bool = False) -> None:
    """Write JSON atomically into same directory as path."""
    path = Path(path)
    _safe_mkdir(path.parent)
    try:
        with tempfile.NamedTemporaryFile("w", delete=False, dir=str(path.parent), encoding="utf-8") as tf:
            json.dump(data, tf, indent=indent, ensure_ascii=ensure_ascii)
            tmpname = tf.name
        os.replace(tmpname, str(path))
    except Exception as e:
        # cleanup tmp if exists
        try:
            if 'tmpname' in locals() and Path(tmpname).exists():
                Path(tmpname).unlink()
        except Exception:
            pass
        raise FileWriteError(f"Failed atomic write to {path}: {e}") from e

def _write_csv(path: Path, rows: List[Dict[str, Any]], fieldnames: Optional[List[str]] = None) -> None:
    _safe_mkdir(path.parent)
    if not rows:
        # create empty file with no rows (headerless)
        path.write_text("", encoding="utf-8")
        return
    if fieldnames is None:
        # preserve deterministic order: keys of first row
        fieldnames = list(rows[0].keys())
    try:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows:
                writer.writerow(r)
    except Exception as e:
        raise FileWriteError(f"Failed writing CSV {path}: {e}") from e

def _load_json(path: Path) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as e:
        raise FileReadError(f"Failed reading JSON {path}: {e}") from e

# --- Main adapter ----------------------------------------------------------
class PersistenceAdapter(PersistenceInterface):
    def __init__(self, output_dir: str | Path = "outputs"):
        self.output_dir = Path(output_dir)
        _safe_mkdir(self.output_dir)
        logger.debug("PersistenceAdapter initialized with output_dir=%s", str(self.output_dir))

    # -------------------------
    # Fluxo A: salvar por imagem
    # -------------------------
    def save_image_detections(self,
                              image_path: str | Path,
                              detections: List[Detection],
                              *,
                              output_dir: Optional[str | Path] = None,
                              file_basename: Optional[str] = None) -> Path:
        """
        Salva um JSON para a imagem com:
         - image_path (absoluto)
         - timestamp (UTC ISO)
         - detections_per_class: {class: count}
         - detections: [ {class, confidence, bbox} ... ]

        Args:
            image_path: caminho para a imagem (será salvo como absoluto)
            detections: lista de detecções (cada uma deve conter 'class' e opcionalmente 'confidence' e 'bbox')
            output_dir: pasta onde salvar (se None usa self.output_dir)
            file_basename: nome base do arquivo sem extensão (se None usa image_module filename + timestamp)

        Returns:
            Path do arquivo JSON gravado (absoluto).
        """
        out_dir = Path(output_dir) if output_dir is not None else self.output_dir
        _safe_mkdir(out_dir)

        img_path = Path(image_path).resolve()
        ts = _utc_now_iso()

        # compute counts per class and normalize detection entries
        counts: Dict[str, int] = defaultdict(int)
        normalized: List[Dict[str, Any]] = []
        for det in detections:
            cls = det.get("class_name") or "unknown"
            counts[cls] += 1
            normalized.append({
                "class": cls,
                "confidence": float(det.get("conf",0.0)),
                "bbox": list(det.get("bbox_xyxy", []))
            })

        # filename
        if file_basename:
            base = file_basename
        else:
            # use image_module stem + timestamp to avoid collisions
            base = f"{img_path.stem}_{ts.replace(':','').replace('+','').replace('-','')}"
        filename = f"{base}.image_module.json"
        path = out_dir / filename
        payload = {
            "image_path": str(img_path),
            "timestamp_utc": ts,
            "detections_per_class": dict(counts),
            "detections": normalized
        }
        logger.info("Saving image_module detections: %s (%d detections, %d classes)",
                    path, len(normalized), len(counts))
        _atomic_write_json(path, payload, indent=2, ensure_ascii=False)
        return path.resolve()

    # -------------------------
    # Fluxo B: agregação batch
    # -------------------------
    def aggregate_batch_from_jsons(self,
                                   json_sources: Optional[List[str | Path]] = None,
                                   *,
                                   json_dir: Optional[str | Path] = None,
                                   batch_name: Optional[str] = None,
                                   output_dir: Optional[str | Path] = None,
                                   export_csv: bool = False,
                                   model_classes: Dict[str,str] = ()) -> Tuple[Path, Dict[str, Any]]:
        """
        Agrega vários JSONs por-imagem e cria um JSON de resumo do batch.

        Args:
          json_sources: lista de arquivos .json por-imagem (se fornecido, usado).
          json_dir: se json_sources for None, varre este diretório para arquivos .json (todos).
          batch_name: nome base para arquivo de saída (ex: "batch_001"); se None, usa "batch_<timestamp>"
          output_dir: destino do JSON de batch; se None usa self.output_dir
          export_csv: se True gera também um CSV resumo
          model_classes: list das classes presente no modelo da filq

        Returns:
          (batch_json_path, batch_dict)
        """
        # collect files
        if json_sources:
            files = [Path(p) for p in json_sources]
        elif json_dir:
            files = sorted(Path(json_dir).glob("*.json"))
        else:
            raise ValueError("Provide json_sources or json_dir to aggregate_batch_from_jsons")

        # filter and load only valid per-image_module JSONs (must contain keys 'image_path' and 'detections')
        valid_items: List[Dict[str, Any]] = []
        for p in files:
            try:
                data = _load_json(p)
            except FileReadError:
                logger.warning("Skipping unreadable JSON: %s", p)
                continue
            if not isinstance(data, dict):
                logger.warning("Skipping JSON not dict: %s", p)
                continue
            # minimal validation for per-image_module JSONs
            if "image_path" in data and "detections" in data:
                valid_items.append(data)
            else:
                logger.debug("Skipping JSON without required keys (image_path,detections): %s", p)

        if not valid_items:
            raise FileReadError("No valid per-image_module JSONs found to aggregate.")

        # perform aggregation
        detections_total: Dict[str, int] = defaultdict(int)
        class_map: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

        for model_class in model_classes.values():
            detections_total[model_class] = 0
            class_map[model_class] = []

        for item in valid_items:
            img_path = str(Path(item["image_path"]).resolve())
            # try to use detections_per_class if present; otherwise compute
            per_class = item.get("detections_per_class")
            if per_class is None:
                # compute from detections array
                tmp = defaultdict(int)
                for d in item.get("detections", []):
                    cls = d.get("class") or d.get("label") or "unknown"
                    tmp[cls] += 1
                per_class = dict(tmp)
            for cls in model_classes.values():
                detections_total[cls] += per_class.get(cls) or 0
                class_map[cls].append({"image_path": img_path, "detections": per_class.get(cls) or 0})

        # build output payload
        ts = _utc_now_iso()
        batch_base = batch_name or f"batch_{ts.replace(':','').replace('+','').replace('-','')}"
        out_dir = Path(output_dir) if output_dir is not None else self.output_dir
        _safe_mkdir(out_dir)
        batch_filename = f"{batch_base}.batch.json"
        batch_path = out_dir / batch_filename

        payload = {
            "batch_path": str(batch_path.resolve()),
            "timestamp_utc": ts,
            "detections_total": dict(detections_total),
            "class": dict(class_map)
        }

        logger.info("Writing batch summary to %s (classes=%d, images=%d)",
                    batch_path, len(class_map), len(valid_items))
        _atomic_write_json(batch_path, payload, indent=2, ensure_ascii=False)

        # optionally export CSV summary per class
        if export_csv:
            csv_rows: List[Dict[str, Any]] = []
            # each row: class, image_path, detections
            for cls, entries in class_map.items():
                for e in entries:
                    csv_rows.append({
                        "class": cls,
                        "image_path": e["image_path"],
                        "detections": e["detections"]
                    })
            csv_path = out_dir / f"{batch_base}.batch.csv"
            _write_csv(csv_path, csv_rows, fieldnames=["class", "image_path", "detections"])
            logger.info("CSV summary written to %s", csv_path)

        return batch_path.resolve(), payload

    # -------------------------
    # Utilities
    # -------------------------
    def load_image_json(self, path: str | Path) -> Dict[str, Any]:
        """Carrega um JSON gerado pelo fluxo por-imagem (validação leve)."""
        p = Path(path)
        data = _load_json(p)
        if not isinstance(data, dict):
            raise FileReadError(f"Loaded JSON is not an object: {p}")
        if "image_path" not in data or "detections" not in data:
            raise FileReadError(f"JSON does not look like per-image_module detections file: {p}")
        return data

    def list_saved_image_jsons(self, directory: Optional[str | Path] = None) -> List[Path]:
        """Lista arquivos .json em directory (default self.output_dir) — useful for aggregation."""
        dirp = Path(directory) if directory is not None else self.output_dir
        if not dirp.exists():
            return []
        return sorted(dirp.glob("*.json"))