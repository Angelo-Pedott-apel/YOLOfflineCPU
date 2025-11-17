"""I/O utilities for RGB images using OpenCV."""
from typing import Optional, List
import os
import cv2
import numpy as np
from PIL import Image, ImageFile
from pillow_heif import register_heif_opener

ImageFile.LOAD_TRUNCATED_IMAGES = True

VALID_EXTENSIONS = {'.icb', '.apng', '.tga', '.eps', '.dib', '.psd', '.tiff', '.webp', '.hif',
                        '.qoi', '.grib', '.flc', '.dcx', '.heifs', '.xbm', '.avif', '.ftu', '.iim',
                        '.tif', '.rgba', '.h5', '.heics', '.jpc', '.emf', '.bufr', '.gbr', '.hdf',
                        '.pcx', '.ftc', '.avifs', '.jpx', '.j2c', '.jp2', '.fli', '.jpe', '.fits',
                        '.jpg', '.mpg', '.vda', '.pxr', '.bmp', '.dds', '.msp', '.pbm', '.pnm', '.ras',
                        '.heic', '.cur', '.pcd', '.xpm', '.jpf', '.jfif', '.pfm', '.bw', '.fit', '.blp',
                        '.icns', '.im', '.j2k', '.pgm', '.vst', '.wmf', '.jpeg', '.sgi', '.mpeg', '.rgb',
                        '.heif', '.ico', '.ppm', '.png', '.ps', '.gif'}

def _validate_path_str(path: str) -> None:
    if not isinstance(path, str) or not path:
        raise ValueError("path must be a non-empty string")


def load_image(path: str) -> np.ndarray:
    """Load image_module from disk using Pillow"""
    _validate_path_str(path)
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    register_heif_opener()
    try:
        img = np.asarray(Image.open(path))

        if img.ndim == 3 and img.shape[2] == 3:
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        elif img.ndim == 2:  # Grayscale
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

    except Exception as e:
        raise RuntimeError(f"Falha ao carregar {path}: {e}")
    return img


def save_image(path: str, image: np.ndarray, *, params: Optional[List[int]] = None) -> None:
    """
    Save BGR image_module (uint8) to disk.

    Args:
        image: np.ndarray in BGR format (OpenCV standard)
    """
    _validate_path_str(path)
    if not isinstance(image, np.ndarray):
        raise TypeError("image_module must be a numpy.ndarray")
    if image.dtype != np.uint8:
        raise ValueError("image_module dtype must be uint8")
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("image_module must be HxWx3")

    ext = os.path.splitext(path)[1]
    if not ext:
        raise ValueError("Destination path must include an extension")

    success, enc = cv2.imencode(ext, image, params or [])
    if not success or enc is None:
        raise ValueError(f"cv2 failed to encode image_module for path: {path}")
    enc.tofile(path)