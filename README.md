# YOLOfflineCPU

Esse projeto é um software que aplica um modelo de detecção YOLO em uma série de imagens/pastas em formato de fila, retornando as detecções, imagens e resumo das filas. O projeto conta com uma interface gráfica, que permite selecionar um modelo diferente para cada fila criada, juntamente com outros padrões de anotação/detecção.

---

## Estrutura do Projeto
```
Core/
├── adapters/ # Adaptadores de persistência e integração
├── app_types/ # Tipos estruturados utilizados na aplicação
├── gui_module/ # Módulo responsável pela interface gráfica
├── image_module/ # Processamento e manipulação de imagens
├── orchestrator_module/ # Coordenação e orquestração de tarefas
└── yolo_module/ # Implementação de detecção com YOLO
```


---

##  Tecnologias utilizadas
- **Python 3.13+**
- **OpenCV**
- **Tkinter**
- **YOLOv/Ultralytics**
- **NumPy**

---

## Instalação e Execução

Clone o repositório e instale as dependências:

```bash
git clone https://github.com/Angelo-Pedott-apel/YOLOfflineCPU.git
cd OfflineDetections
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
python app.py

```
Estrutura geral

```

├── app.py               # Script principal
├── Core/                # Código modular da aplicação
├── outputs/             # Saídas geradas (logs, imagens, etc.)
├── requirements.txt     # Dependências do projeto
├── .gitignore           # Exclusões do Git
└── README.md            # Documentação do projeto
```
