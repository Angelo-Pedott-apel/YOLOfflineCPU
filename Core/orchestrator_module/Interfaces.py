from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

import numpy as np


@dataclass
class Detection:
    class_id: int
    class_name: str
    conf: float
    bbox: List[float]  # [x1, y1, x2, y2]


@dataclass
class ImageResult:
    file_path: str
    detections: List[Detection]
    processing_time_ms: int
    annotated_path: Optional[str] = None
    side_by_side_path: Optional[str] = None
    extra: Dict[str, Any] = None


@dataclass
class BatchResult:
    task_id: str
    status: str  # finished | cancelled | error | empty
    results: List[ImageResult]
    metadata: Dict[str, Any]
    processed_count: int
    duration_s: float
    message: Optional[str] = None


class ImageProcessorInterface(ABC):
    """
    Contrato para adaptadores responsáveis pela manipulação de imagens, incluindo:
    - listagem
    - carregamento
    - edição e anotação
    - composição
    - salvamento
    """

    @abstractmethod
    def list_images(self, path: str) -> List[str]:
        """
        Retorna lista de caminhos absolutos de imagens válidas.
        Deve aceitar diretórios ou arquivos individuais.
        """

    @abstractmethod
    def annotate_image(self, image: np.ndarray, detections: Dict[str, Any], yolo_config: Dict[str, Any]) -> np.ndarray:
        """
        Desenha caixas delimitadoras na imagem com base nas detecções fornecidas.
        Espera detecções no formato:
        { "detections": [ { "bbox_xyxy": [...] }, ... ] }
        """

    @abstractmethod
    def create_composite(self, original: np.ndarray, annotated: np.ndarray) -> np.ndarray:
        """
        Cria imagem comparativa lado a lado (original à esquerda, anotada à direita).
        """

    @abstractmethod
    def load_folder_as_np(self, path: str) -> List[np.ndarray]:
        """
        Carrega todas as imagens de um diretório
        e retorna uma lista de np.ndarray.
        """

    @abstractmethod
    def resize(self, image: np.ndarray) -> np.ndarray:
        """
        Redimensiona uma imagem mantendo proporção.
        """

    @abstractmethod
    def save_image(self, image: np.ndarray, path: str) -> None:
        """
        Salva a imagem no caminho informado.
        """

    def load_image_as_np(self, path:str) -> np.ndarray:
        """
        Load image_module as np
        """


class DetectorInterface(ABC):
    """
    Interface gerada a partir do comportamento da classe concreta DetectorAdapter.
    """

    @abstractmethod
    def load(self):
        """Carrega o modelo em memória."""

    @abstractmethod
    def unload(self):
        """Libera recursos associados ao modelo."""

    @abstractmethod
    def detect_single_np(self, image: np.ndarray, path: str) -> Dict[str, Any]:
        """
        Executa detecção em uma única imagem numpy.
        Retorna deteções formatadas.
        """

    @abstractmethod
    def detect_np_list(self, images: List[np.ndarray], paths: List[str]) -> List[Dict[str, Any]]:
        """Executa detecções em múltiplas imagens."""

    @abstractmethod
    def detections_to_bbox(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Converte as deteções para formato de bounding-box."""


    @abstractmethod
    def get_model_classes(self) -> Dict[str, str]:
        """Retorna um dicionário com o número e nome das classes que o modelo pode responder"""

class PersistenceInterface(ABC):
    """
    Contrato para adaptadores responsáveis por persistência de dados:
    - salvar JSON por imagem
    - agregar JSONs em batch
    - carregar JSON individual
    - listar JSONs salvos
    """
    @abstractmethod
    def save_image_detections(
        self,
        image_path: str | Path,
        detections: List[Dict[str, Any]],
        *,
        output_dir: Optional[str | Path] = None,
        file_basename: Optional[str] = None
    ) -> Path:
        """
        Salva um arquivo JSON contendo metadados e detecções referentes a uma imagem.

        Deve gerar:
        - caminho absoluto da imagem original
        - timestamp UTC ISO
        - contagem por classe
        - lista normalizada de detecções

        Retorna o caminho absoluto do JSON salvo.
        """

    @abstractmethod
    def aggregate_batch_from_jsons(
        self,
        json_sources: Optional[List[str | Path]] = None,
        *,
        json_dir: Optional[str | Path] = None,
        batch_name: Optional[str] = None,
        output_dir: Optional[str | Path] = None,
        export_csv: bool = False,
        model_classes: Dict[str,str] = None,
    ) -> Tuple[Path, Dict[str, Any]]:
        """
        Agrega múltiplos JSONs individuais (salvos pelo método anterior) em um JSON de batch.

        Regras esperadas:
        - json_sources prevalece sobre json_dir
        - somente JSONs contendo (image_path, detections) são válidos
        - gera um JSON com totais por classe e mapeamento por imagem
        - opcionalmente exporta um CSV

        Retorna:
        (caminho para o JSON de batch, payload do batch)
        """

    # -------------------------
    # Utilidades
    # -------------------------
    @abstractmethod
    def load_image_json(self, path: str | Path) -> Dict[str, Any]:
        """
        Carrega e valida minimamente um JSON individual de detecções.

        Deve assegurar:
        - objeto JSON
        - conter 'image_path' e 'detections'
        """

    @abstractmethod
    def list_saved_image_jsons(self, directory: Optional[str | Path] = None) -> List[Path]:
        """
        Lista todos os arquivos JSON existentes em `directory`
        (ou no diretório padrão de saída se None).

        Não carrega conteúdos; apenas devolve os Paths.
        """
