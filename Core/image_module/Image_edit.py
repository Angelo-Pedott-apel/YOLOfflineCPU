"""Resize and combine images side by side (RGB)."""
from typing import Optional
import numpy as np
import cv2


def resize_with_aspect(image: np.ndarray, target_width: Optional[int]=None, target_height: Optional[int]=None) -> np.ndarray:
    if not isinstance(image, np.ndarray) or image.ndim!=3 or image.shape[2]!=3:
        raise ValueError("image_module must be HxWx3 RGB")
    h, w = image.shape[:2]
    if not target_width and not target_height:
        raise ValueError("target_width or target_height required")
    if target_height:
        scale = target_height / h
        new_size = (int(round(w*scale)), int(round(target_height)))
    else:
        print(target_width, target_height)
        scale = target_width / w
        new_size = (int(round(target_width)), int(round(h*scale)))
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)


def combine_side_by_side(original: np.ndarray, annotated: np.ndarray, *, match_to: str='annotated') -> np.ndarray:
    if match_to not in {'annotated','original'}:
        raise ValueError("match_to must be 'annotated' or 'original'")
    if match_to=='annotated':
        target_h=annotated.shape[0]
        left=resize_with_aspect(original, target_height=target_h)
        right=annotated
    else:
        target_h=original.shape[0]
        left=original
        right=resize_with_aspect(annotated, target_height=target_h)
    h=min(left.shape[0], right.shape[0])
    left,right=left[:h],right[:h]
    return np.concatenate([left,right], axis=1)