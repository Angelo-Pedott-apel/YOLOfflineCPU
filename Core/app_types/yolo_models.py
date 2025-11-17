from typing import TypedDict, List, Dict

class Detection(TypedDict):
    class_name : str
    conf: float
    bbox_xyxy: List[float]

class FormatedDetections(TypedDict):
    file_path: str
    timestamp: str
    num_detections: int
    detections: List[Detection]

