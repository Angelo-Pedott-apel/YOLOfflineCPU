from typing import Tuple, TypedDict


class YoloConfi123g(TypedDict):
    model_path: str
    conf_thres: float
    iou_thres: float
    show_labels: bool
    show_conf: bool
    line_color: Tuple[int, int, int]
    line_thickness: int
    device: str
    imgsz: int
