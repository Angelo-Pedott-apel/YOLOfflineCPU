"""
ImageProcessor Adapter
----------------------
Implementação concreta do contrato ImageProcessorAdapter,
integrando o módulo image_utils ao núcleo da aplicação (TaskManager).
"""

from Core.orchestrator_module.Interfaces import ImageProcessorInterface
from Core.image_module.image_yolo import *
from Core.image_module.Image_IO import *
from Core.image_module.Image_edit import *
from Core.app_types.gui_models import YoloConfig


class ImageProcessorAdapter(ImageProcessorInterface):
    """
    Implementação do adapter responsável pela manipulação e
    preparação de imagens antes e depois da inferência.
    """

    VALID_EXTENSIONS = {'.icb', '.apng', '.tga', '.eps', '.dib', '.psd', '.tiff', '.webp', '.hif',
                        '.qoi', '.grib', '.flc', '.dcx', '.heifs', '.xbm', '.avif', '.ftu', '.iim',
                        '.tif', '.rgba', '.h5', '.heics', '.jpc', '.emf', '.bufr', '.gbr', '.hdf',
                        '.pcx', '.ftc', '.avifs', '.jpx', '.j2c', '.jp2', '.fli', '.jpe', '.fits',
                        '.jpg', '.mpg', '.vda', '.pxr', '.bmp', '.dds', '.msp', '.pbm', '.pnm', '.ras',
                        '.heic', '.cur', '.pcd', '.xpm', '.jpf', '.jfif', '.pfm', '.bw', '.fit', '.blp',
                        '.icns', '.im', '.j2k', '.pgm', '.vst', '.wmf', '.jpeg', '.sgi', '.mpeg', '.rgb',
                        '.heif', '.ico', '.ppm', '.png', '.ps', '.gif'}


    def list_images(self, path: str) -> List[str]:
        """
        Retorna lista de caminhos absolutos de imagens válidas.
        Aceita diretórios ou arquivos individuais.
        """
        if not os.path.exists(path):
            raise FileNotFoundError(f"Caminho não encontrado: {path}")

        if os.path.isfile(path):
            ext = os.path.splitext(path)[1].lower()
            return [os.path.abspath(path)]if ext in self.VALID_EXTENSIONS else []

        image_paths = []
        for root, _, files in os.walk(path):
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in self.VALID_EXTENSIONS:
                    image_paths.append(os.path.join(root, file))

        return sorted(image_paths)

    def annotate_image(self, image: np.ndarray, detections: List[Detection], yolo_config: YoloConfig) -> np.ndarray:
        """
        Desenha caixas delimitadoras com base nas detecções recebidas.
        Espera detecções no formato:
        [{ "class": str, "conf": float, "bbox": [x1, y1, x2, y2] }, ...]
        """
        if not isinstance(image, np.ndarray):
            raise TypeError("A imagem deve ser um np.ndarray.")

        if not detections:
            return image.copy()

        annotated = draw_annotations(image.copy(),
                                     detections,
                                     thickness=yolo_config["line_thickness"],
                                     conf=yolo_config["show_conf"],
                                     labels=yolo_config["show_labels"],
                                     color=yolo_config["line_color"])
        return annotated

    def create_composite(self, original: np.ndarray, annotated: np.ndarray) -> np.ndarray:
        """
        Cria imagem comparativa lado a lado (original à esquerda, anotada à direita).
        """
        if not isinstance(original, np.ndarray) or not isinstance(annotated, np.ndarray):
            raise TypeError("As imagens devem ser np.ndarray.")

        return combine_side_by_side(original, annotated)

    def load_folder_as_np(self, path: str) -> List[np.ndarray]:

        images_path_list = self.list_images(path)

        print(images_path_list)

        np_images = []

        for image_path in images_path_list:

            loaded_image = load_image(image_path)

            np_images.append(loaded_image)

        return np_images

    def resize(self, image: np.ndarray) -> np.ndarray:

        resized = resize_with_aspect(image,960,1280)

        return resized


    def save_image(self, image: np.ndarray, path: str) -> None:

        save_image(path, image)

    def load_image_as_np(self, path:str) -> np.ndarray:

        return load_image(path)