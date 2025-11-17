"""Draw bounding boxes (xyxy) on RGB images. No labels/confidence."""
from typing import List, Tuple, Sequence, Union
import numpy as np
import cv2

from Core.app_types.yolo_models import Detection

Box = Tuple[Union[int, float], Union[int, float], Union[int, float], Union[int, float]]


def _validate_image_rgb(image: np.ndarray) -> None:
    if not isinstance(image, np.ndarray):
        raise TypeError("image_module must be a numpy.ndarray")
    if image.dtype != np.uint8:
        raise ValueError("image_module dtype must be uint8")
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("image_module must be HxWx3 RGB")


def _validate_boxes(boxes: Sequence[Box], image_shape: Tuple[int, int, int]) -> List[Tuple[int, int, int, int]]:
    h, w, _ = image_shape
    out = []
    for b in boxes:
        if not (isinstance(b, (list, tuple)) and len(b) == 4):
            raise ValueError(f"Invalid box: {b}")
        x1, y1, x2, y2 = [int(round(v)) for v in b]
        x1, y1 = max(0, min(x1, w-1)), max(0, min(y1, h-1))
        x2, y2 = max(0, min(x2, w-1)), max(0, min(y2, h-1))
        if x2 <= x1 or y2 <= y1:
            raise ValueError(f"Invalid box with non-positive area: {b}")
        out.append((x1, y1, x2, y2))
    return out

def draw_annotations(
        image: np.ndarray,
        detections: List[Detection],
        thickness: int,
        labels: bool,
        conf: bool,
        color: (int,int,int)) -> np.ndarray:
    color = (color[2], color[1], color[0]) # Need to change ro bgr for later be converted back to rgb
    label_margin = 3
    out = image.copy()

    for det in detections:

        bbox = det['bbox_xyxy']
        det_class =det['class_name']
        det_conf = det['conf']
        label = ''

        out = cv2.rectangle(out,
                            (int(bbox[0]), int(bbox[1])),
                            (int(bbox[2]), int(bbox[3])),
                            color=color,
                            thickness=thickness)

        if labels and conf:
            label = f"{det_class} : {det_conf:0.2f}"
        elif labels and (not conf):
            label = f"{det_class}"
        elif (not labels) and conf:
            label = f"{det_conf:0.2f}"

        if label!='':
            label_size = cv2.getTextSize(label,
                                         fontFace=cv2.FONT_HERSHEY_SIMPLEX,
                                         fontScale=1, thickness=1)
            label_w, label_h = label_size[0]
            label_w += 2 * label_margin
            label_h += 2 * label_margin

            out = cv2.rectangle(out,
                                (int(bbox[0]), int(bbox[1])),
                                (int(bbox[0])+label_w, int(bbox[1])-label_h),
                                color,
                                thickness = -1)
            cv2.putText(out,
                        label,
                        (int(bbox[0]) + label_margin, int(bbox[1]) - label_margin),
                        fontFace=cv2.FONT_HERSHEY_SIMPLEX,
                        fontScale=1.0, color=(255, 255, 255),
                        thickness=1)


    return out