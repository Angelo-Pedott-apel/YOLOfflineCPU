from typing import Tuple, TypedDict, Optional


class YoloConfig(TypedDict):
    model_path: str
    conf_thres: float
    iou_thres: float
    show_labels: bool
    show_conf: bool
    line_color: Tuple[int, int, int]
    line_thickness: int
    device: str
    imgsz: int

class QueueDialogOut(TypedDict):
    queue_id: str
    output_dir: str
    yolo_config: YoloConfig

class TaskOptions(TypedDict):
    save_annotated: bool
    save_composite: bool
    save_json: bool
    save_csv: bool

class TaskDialogOut(TypedDict):
    image_paths: str
    options: TaskOptions

class StatusEmit(TypedDict):
    event: str
    queue_id: Optional[str]
    task_id: Optional[str]

    total: Optional[int]
    completed: Optional[int]
    current: Optional[int]

    message: Optional[str]
    error: Optional[str]
    traceback: Optional[str]