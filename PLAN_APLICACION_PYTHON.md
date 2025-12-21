# Plan: Conversión de PoC1.ipynb a Aplicación Python Local con GPU

## Contexto

El notebook `PoC/PoC1.ipynb` (99 celdas) contiene:
- **Sprint 1** (celdas 1-61): Detección RF-DETR + Tracking SAM2 + Métricas
- **Sprint 2** (celdas 62-99): Calibración de homografía + Transformación de posiciones

**Objetivo:** Convertir todo el código a una aplicación Python modular ejecutable en local con optimización GPU.

---

## Análisis del Código Actual

### Funcionalidades Implementadas

#### Sprint 1
1. **Setup y configuración** (celdas 1-7)
   - Validación GPU: `torch.cuda.is_available()`
   - Configuración CUDA para ONNX Runtime
   - Gestión de directorios (videos/source, videos/output, results/)
   - API Keys (Roboflow, HuggingFace)

2. **Detección de jugadores con RF-DETR** (celdas 16-25)
   - Modelo: `Basketball Player Detection` de Roboflow
   - Inferencia sobre frames extraídos del vídeo
   - Clases detectadas: player, ball, player-jump-shot, player-layup-dunk, player-in-possession, etc.
   - Output: `detections_raw.csv`

3. **Tracking con SAM2** (celdas 28-44)
   - Modelo: SAM2 (Segment Anything Model 2) con predictor de cámara
   - Clase custom: `SAM2Tracker` con métodos `prompt_first_frame()` y `propagate()`
   - Uso de GPU: `torch.inference_mode()` + `torch.autocast("cuda")`
   - Optimización implementada: Procesar cada 3 frames + interpolación
   - Output: `detections_tracked.csv`, vídeo anotado

4. **Generación de métricas** (celdas 48-60)
   - Asociación de acciones RF-DETR con tracks SAM2
   - Métricas por jugador: tiempo_visible_s, tiempo_posesion_s, tiros_3, layups, tapones
   - Output: `stats_sprint1.csv`, gráfica PNG

#### Sprint 2
5. **Calibración de homografía** (celdas 62-99)
   - Selector interactivo de puntos (OpenCV `cv2.setMouseCallback`)
   - Cálculo de matriz H con `cv2.findHomography`
   - Validación visual sobre pista canónica
   - Output: `homography_calibration.json`, `homography_matrix.npy`

### Dependencias Clave

**Core:**
- `torch` - PyTorch para SAM2 (GPU crítico)
- `cv2` (opencv-python) - Procesamiento de vídeo y homografía
- `numpy`, `pandas` - Procesamiento de datos
- `supervision` (sv) - Utilidades de visión por computador

**Modelos:**
- `inference` (Roboflow SDK) - Detección RF-DETR
- `sam2` - Tracking con segmentación
- `hydra`, `omegaconf` - Configuración de SAM2

**Visualización:**
- `matplotlib` - Gráficas y visualizaciones
- `tqdm` - Barras de progreso

**Jupyter-específico (eliminar):**
- `IPython.display` - Video, Image, display

### Uso de GPU Actual

1. **SAM2 Tracker** (celda 30):
```python
device = "cuda" if torch.cuda.is_available() else "cpu"
predictor = build_sam2_camera_predictor(config, checkpoint)
```

2. **Inferencia SAM2** (celda 31, 37):
```python
with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
    tracker_ids, mask_logits = self.predictor.track(frame)
```

3. **ONNX Runtime** (celda 2):
```python
os.environ["ONNXRUNTIME_EXECUTION_PROVIDERS"] = "[CUDAExecutionProvider]"
```

---

## Arquitectura de la Aplicación Python

### Estructura de Archivos Propuesta

```
saski/
├── saski_app/                    # Paquete principal
│   ├── __init__.py
│   ├── config.py                 # Configuración y constantes
│   ├── models/                   # Módulos de modelos
│   │   ├── __init__.py
│   │   ├── detector.py           # RF-DETR detector
│   │   ├── tracker.py            # SAM2 tracker
│   │   └── homography.py         # Calibración y transformación
│   ├── processors/               # Procesamiento de datos
│   │   ├── __init__.py
│   │   ├── video_processor.py    # Lectura/escritura de vídeo
│   │   ├── metrics.py            # Cálculo de estadísticas
│   │   └── interpolation.py      # Interpolación de frames
│   ├── visualization/            # Visualizaciones
│   │   ├── __init__.py
│   │   ├── annotator.py          # Anotación de frames
│   │   ├── charts.py             # Gráficas y heatmaps
│   │   └── court.py              # Dibujo de pista canónica
│   └── utils/                    # Utilidades
│       ├── __init__.py
│       ├── gpu.py                # Detección y configuración GPU
│       └── io.py                 # Entrada/salida de archivos
│
├── main.py                       # Script principal CLI
├── gui.py                        # (Opcional) Interfaz gráfica
├── requirements.txt              # Dependencias
├── config.yaml                   # Configuración general
├── setup.py                      # Instalación del paquete
└── README_APP.md                 # Documentación de la app

# Mantener:
├── PoC/PoC1.ipynb               # Notebook original (referencia)
├── calibration/                 # Datos de calibración
├── videos/                      # Vídeos entrada/salida
└── results/                     # Outputs generados
```

---

## Módulos Principales

### 1. `config.py` - Configuración centralizada

```python
from pathlib import Path
from dataclasses import dataclass
import torch

@dataclass
class SaskiConfig:
    # Directorios
    VIDEO_SOURCE_DIR: Path = Path("videos/source")
    VIDEO_OUTPUT_DIR: Path = Path("videos/output")
    RESULTS_DIR: Path = Path("results")
    CALIBRATION_DIR: Path = Path("calibration")

    # Modelos
    ROBOFLOW_MODEL_ID: str = "basketball-player-detection/5"
    SAM2_CHECKPOINT: Path = Path("checkpoints/sam2.1_hiera_large.pt")
    SAM2_CONFIG: str = "sam2.1/sam2.1_hiera_l.yaml"

    # GPU
    DEVICE: str = "cuda" if torch.cuda.is_available() else "cpu"
    USE_MIXED_PRECISION: bool = True  # torch.autocast

    # Procesamiento
    TRACKING_SKIP_FRAMES: int = 3
    INFERENCE_CONFIDENCE: float = 0.3

    # API Keys
    ROBOFLOW_API_KEY: str = ""  # Cargar desde env
    HF_API_KEY: str = ""
```

### 2. `models/detector.py` - Detección RF-DETR

```python
class BasketballDetector:
    """Detector de jugadores usando RF-DETR de Roboflow"""

    def __init__(self, config: SaskiConfig):
        self.config = config
        self.model = self._load_model()

    def _load_model(self):
        """Carga modelo desde Roboflow"""
        from inference import get_model
        return get_model(
            model_id=self.config.ROBOFLOW_MODEL_ID,
            api_key=self.config.ROBOFLOW_API_KEY
        )

    def detect_frame(self, frame: np.ndarray) -> sv.Detections:
        """Ejecuta detección en un frame"""
        results = self.model.infer(frame, confidence=self.config.INFERENCE_CONFIDENCE)
        return sv.Detections.from_inference(results)

    def detect_video(self, video_path: Path) -> List[sv.Detections]:
        """Procesa vídeo completo"""
        # Implementación con tqdm para progreso
        pass
```

### 3. `models/tracker.py` - Tracking SAM2

```python
class SAM2Tracker:
    """Tracker de jugadores usando SAM2 con optimización GPU"""

    def __init__(self, config: SaskiConfig):
        self.config = config
        self.device = config.DEVICE
        self.predictor = self._load_sam2()
        self._prompted = False

    def _load_sam2(self):
        """Carga SAM2 con configuración GPU"""
        from sam2.build_sam import build_sam2_camera_predictor

        predictor = build_sam2_camera_predictor(
            str(self.config.SAM2_CONFIG),
            str(self.config.SAM2_CHECKPOINT)
        )

        # Configurar device
        if self.device == "cuda":
            predictor = predictor.to(self.device)

        return predictor

    def prompt_first_frame(self, frame: np.ndarray, detections: sv.Detections):
        """Inicializa tracking en el primer frame"""
        # Implementación actual del notebook
        pass

    def propagate(self, frame: np.ndarray) -> sv.Detections:
        """Propaga tracking con optimización GPU"""
        if not self._prompted:
            raise RuntimeError("Call prompt_first_frame first")

        # Usar GPU con mixed precision
        with torch.inference_mode():
            if self.config.USE_MIXED_PRECISION and self.device == "cuda":
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    tracker_ids, mask_logits = self.predictor.track(frame)
            else:
                tracker_ids, mask_logits = self.predictor.track(frame)

        # Procesar resultados
        # ... (código actual del notebook)
        pass

    def track_video_optimized(self, video_path: Path, initial_detections: sv.Detections):
        """Tracking completo con interpolación (3x más rápido)"""
        # Implementación con TRACKING_SKIP_FRAMES
        pass
```

### 4. `models/homography.py` - Calibración de homografía

```python
class HomographyCalibrator:
    """Calibración y transformación de coordenadas"""

    def __init__(self, config: SaskiConfig):
        self.config = config
        self.H = None  # Matriz de homografía

    def calibrate_interactive(self, reference_frame: np.ndarray):
        """Selector interactivo de puntos (OpenCV)"""
        # Implementación actual con cv2.setMouseCallback
        # NOTA: Para GUI, usar herramienta diferente
        pass

    def load_calibration(self, calib_file: Path):
        """Carga calibración desde JSON"""
        with open(calib_file) as f:
            data = json.load(f)

        points_image = np.array(data['points_image'], dtype=np.float32)
        points_court = np.array(data['points_court'], dtype=np.float32)

        self.H, _ = cv2.findHomography(points_image, points_court)

    def transform_point(self, x: float, y: float) -> Tuple[float, float]:
        """Transforma punto imagen -> pista"""
        pt = np.array([[[x, y]]], dtype=np.float32)
        transformed = cv2.perspectiveTransform(pt, self.H)
        return transformed[0][0]

    def transform_detections(self, detections_df: pd.DataFrame) -> pd.DataFrame:
        """Transforma todas las detecciones a coordenadas de pista"""
        # Calcular centro inferior de cada bbox
        # Aplicar transformación
        pass
```

### 5. `processors/video_processor.py` - Procesamiento de vídeo

```python
class VideoProcessor:
    """Manejo de entrada/salida de vídeo con optimización GPU"""

    def __init__(self, config: SaskiConfig):
        self.config = config

    def read_frames(self, video_path: Path, skip_frames: int = 1):
        """Generador de frames con skip opcional"""
        for idx, frame in enumerate(sv.get_video_frames_generator(str(video_path))):
            if idx % skip_frames == 0:
                yield idx, frame

    def write_annotated_video(
        self,
        video_path: Path,
        output_path: Path,
        detections_history: List[sv.Detections],
        annotators: List
    ):
        """Genera vídeo anotado con GPU si disponible"""
        # Usar cv2.VideoWriter
        # Aplicar anotadores frame por frame
        pass
```

### 6. `processors/metrics.py` - Cálculo de estadísticas

```python
class MetricsCalculator:
    """Calcula métricas de jugadores"""

    def __init__(self, config: SaskiConfig):
        self.config = config

    def calculate_player_stats(
        self,
        detections_df: pd.DataFrame,
        video_info: sv.VideoInfo
    ) -> pd.DataFrame:
        """Calcula todas las métricas por track_id"""
        # Tiempo visible
        # Tiempo posesión
        # Tiros, layups, tapones
        # Retorna DataFrame con stats
        pass

    def generate_charts(self, stats_df: pd.DataFrame, output_dir: Path):
        """Genera gráficas de estadísticas"""
        # Usar matplotlib
        # Exportar PNGs
        pass
```

### 7. `utils/gpu.py` - Gestión de GPU

```python
def setup_gpu():
    """Configura GPU para máximo rendimiento"""
    import torch
    import os

    if torch.cuda.is_available():
        print(f"GPU detectada: {torch.cuda.get_device_name(0)}")
        print(f"CUDA version: {torch.version.cuda}")
        print(f"Memoria disponible: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")

        # Configurar ONNX Runtime
        os.environ["ONNXRUNTIME_EXECUTION_PROVIDERS"] = "[CUDAExecutionProvider]"

        # Optimizaciones
        torch.backends.cudnn.benchmark = True

        return "cuda"
    else:
        print("GPU no disponible. Usando CPU.")
        return "cpu"

def check_gpu_memory():
    """Monitorea uso de memoria GPU"""
    if torch.cuda.is_available():
        allocated = torch.cuda.memory_allocated() / 1e9
        reserved = torch.cuda.memory_reserved() / 1e9
        return {"allocated_gb": allocated, "reserved_gb": reserved}
    return None
```

---

## Script Principal: `main.py`

```python
#!/usr/bin/env python3
"""
Saski Analytics - Aplicación principal
Análisis de baloncesto con visión por computador
"""

import argparse
from pathlib import Path
from saski_app.config import SaskiConfig
from saski_app.utils.gpu import setup_gpu
from saski_app.models.detector import BasketballDetector
from saski_app.models.tracker import SAM2Tracker
from saski_app.models.homography import HomographyCalibrator
from saski_app.processors.video_processor import VideoProcessor
from saski_app.processors.metrics import MetricsCalculator

def main():
    parser = argparse.ArgumentParser(description="Saski Basketball Analytics")

    # Comandos
    subparsers = parser.add_subparsers(dest='command', help='Comando a ejecutar')

    # Comando: analyze (pipeline completo)
    analyze_parser = subparsers.add_parser('analyze', help='Analizar vídeo completo')
    analyze_parser.add_argument('video', type=Path, help='Ruta al vídeo')
    analyze_parser.add_argument('--skip-frames', type=int, default=3, help='Procesar cada N frames')
    analyze_parser.add_argument('--output', type=Path, help='Directorio de salida')
    analyze_parser.add_argument('--calibration', type=Path, help='Archivo de calibración homografía')

    # Comando: calibrate (solo calibración)
    calibrate_parser = subparsers.add_parser('calibrate', help='Calibrar homografía')
    calibrate_parser.add_argument('video', type=Path, help='Ruta al vídeo')
    calibrate_parser.add_argument('--frame', type=int, default=100, help='Número de frame')
    calibrate_parser.add_argument('--output', type=Path, help='Archivo JSON de salida')

    # Comando: detect (solo detección)
    detect_parser = subparsers.add_parser('detect', help='Solo detección RF-DETR')
    detect_parser.add_argument('video', type=Path, help='Ruta al vídeo')

    args = parser.parse_args()

    # Setup GPU
    device = setup_gpu()
    config = SaskiConfig(DEVICE=device)

    # Ejecutar comando
    if args.command == 'analyze':
        run_full_pipeline(args, config)
    elif args.command == 'calibrate':
        run_calibration(args, config)
    elif args.command == 'detect':
        run_detection_only(args, config)
    else:
        parser.print_help()

def run_full_pipeline(args, config):
    """Pipeline completo: detección + tracking + métricas + homografía"""
    print(f"\n{'='*60}")
    print("SASKI ANALYTICS - PIPELINE COMPLETO")
    print(f"{'='*60}\n")

    video_path = args.video
    output_dir = args.output or config.RESULTS_DIR

    # 1. Detección
    print("1/5 Detección de jugadores con RF-DETR...")
    detector = BasketballDetector(config)
    detections_list = detector.detect_video(video_path)

    # 2. Tracking
    print("2/5 Tracking con SAM2 (optimizado)...")
    tracker = SAM2Tracker(config)
    tracked_detections = tracker.track_video_optimized(video_path, detections_list[0])

    # 3. Métricas
    print("3/5 Calculando métricas...")
    metrics_calc = MetricsCalculator(config)
    stats_df = metrics_calc.calculate_player_stats(tracked_detections, video_path)

    # 4. Homografía (si hay calibración)
    if args.calibration:
        print("4/5 Transformando posiciones a pista...")
        homography = HomographyCalibrator(config)
        homography.load_calibration(args.calibration)
        positions_df = homography.transform_detections(tracked_detections)

    # 5. Exportar
    print("5/5 Generando outputs...")
    # Guardar CSVs, vídeo anotado, gráficas

    print(f"\n✓ Análisis completado. Resultados en: {output_dir}")

if __name__ == "__main__":
    main()
```

---

## Optimizaciones GPU

### 1. **PyTorch y SAM2**
- Usar `torch.inference_mode()` para desactivar gradientes
- Aplicar `torch.autocast("cuda")` para mixed precision (bfloat16)
- Configurar `torch.backends.cudnn.benchmark = True` para optimizar convolutions

### 2. **ONNX Runtime**
- Configurar `CUDAExecutionProvider` para RF-DETR
- Verificar compatibilidad de versión CUDA

### 3. **Batch Processing** (Mejora futura)
- Procesar múltiples frames en batch cuando sea posible
- Reducir transferencias CPU↔GPU

### 4. **Caché de Memoria**
- Liberar memoria GPU entre fases: `torch.cuda.empty_cache()`
- Monitorear uso con `torch.cuda.memory_allocated()`

---

## Instalación y Dependencias

### `requirements.txt`

```txt
# Core
torch>=2.0.0
torchvision>=0.15.0
opencv-python>=4.8.0
numpy>=1.24.0
pandas>=2.0.0

# Modelos
inference-gpu>=0.9.0  # Roboflow con GPU
segment-anything-2  # SAM2
supervision>=0.18.0

# Configuración
hydra-core>=1.3.0
omegaconf>=2.3.0

# Visualización
matplotlib>=3.7.0
seaborn>=0.12.0
tqdm>=4.65.0

# Utilidades
gdown  # Descarga de vídeos (opcional)
```

### `setup.py`

```python
from setuptools import setup, find_packages

setup(
    name="saski-analytics",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "torch>=2.0.0",
        "opencv-python>=4.8.0",
        # ... resto de requirements.txt
    ],
    entry_points={
        'console_scripts': [
            'saski=main:main',
        ],
    },
    python_requires=">=3.9",
)
```

---

## Migración Paso a Paso

### Fase 1: Estructura base
1. Crear estructura de carpetas
2. Mover código de configuración a `config.py`
3. Implementar `utils/gpu.py`

### Fase 2: Módulos de modelos
1. Extraer `BasketballDetector` del notebook
2. Extraer `SAM2Tracker` del notebook
3. Adaptar código para usar `config`

### Fase 3: Procesadores
1. Implementar `VideoProcessor`
2. Implementar `MetricsCalculator`
3. Implementar interpolación

### Fase 4: Homografía
1. Implementar `HomographyCalibrator`
2. Adaptar selector de puntos (considerar alternativa no-interactiva para CLI)

### Fase 5: Script principal
1. Crear `main.py` con argparse
2. Integrar todos los módulos
3. Pruebas end-to-end

### Fase 6: Optimización GPU
1. Validar uso de GPU en cada módulo
2. Añadir monitoreo de memoria
3. Benchmarks de rendimiento

---

## Consideraciones Importantes

### Selector Interactivo de Puntos
El código actual usa `cv2.setMouseCallback` que requiere ventana X11/display.

**Opciones:**
1. **Mantener para uso local** (mejor opción): Funciona en Windows/Linux con display
2. **Alternativa CLI**: Mostrar frame, usuario ingresa coordenadas por terminal
3. **GUI con Tkinter/PyQt**: Interfaz más amigable (fase futura)

### API Keys
- Cargar desde variables de entorno: `os.getenv("ROBOFLOW_API_KEY")`
- O desde archivo `.env` con `python-dotenv`

### Checkpoints SAM2
- Asegurar que `checkpoints/sam2.1_hiera_large.pt` esté descargado
- Añadir script de descarga automática si no existe

### Testing
- Crear `tests/` con pytest
- Tests unitarios para cada módulo
- Test de integración del pipeline completo

---

## Entregables

1. **Paquete Python** `saski_app/` modular y reutilizable
2. **Script CLI** `main.py` con comandos: analyze, calibrate, detect
3. **Documentación** `README_APP.md` con instrucciones de uso
4. **Optimización GPU** validada y documentada
5. **Ejemplos** de uso con vídeos de prueba

---

## Próximos Pasos Opcionales (Futuro)

1. **GUI con Streamlit/Gradio**
   - Interfaz web para upload de vídeos
   - Visualización interactiva de resultados
   - Selector de puntos más amigable

2. **API REST con FastAPI**
   - Endpoints para procesamiento asíncrono
   - Cola de trabajos con Celery
   - Servir resultados vía web

3. **Docker**
   - Containerización con soporte GPU (nvidia-docker)
   - Imagen lista para deploy

4. **Batch processing**
   - Procesar múltiples vídeos en paralelo
   - Uso de múltiples GPUs si disponibles
