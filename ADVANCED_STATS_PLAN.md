# 🏀 SASKI Analytics - Advanced Statistics Enhancement Plan

**Versión:** 2.0
**Objetivo:** Transformar estadísticas básicas en analytics de nivel profesional (NBA/Euroleague)

---

## 📊 ESTADO ACTUAL

### Estadísticas Implementadas (Básicas)

```python
Por jugador (track_id):
├── tiempo_visible_s       # Tiempo total en cancha
├── tiempo_posesion_s      # Tiempo con balón
├── tiros_3                # Intentos de jump shot
└── layups                 # Intentos de layup/mate
```

**Total: 4 métricas básicas**

### Clases RF-DETR Disponibles pero NO Usadas

```python
❌ player-shot-block      # Tapones/bloqueos
❌ ball-in-basket         # Canastas anotadas
❌ ball                   # Posición del balón
❌ rim                    # Posición del aro
❌ number                 # Dorsales OCR
```

---

## 🎯 PAQUETE DE MEJORAS - 3 NIVELES

### **NIVEL 1: Métricas Avanzadas Básicas** (1-2 días)
Usar TODAS las clases detectadas por RF-DETR

### **NIVEL 2: Métricas Espaciales y de Movimiento** (2-3 días)
Usar tracking + homografía para análisis espacial

### **NIVEL 3: Analytics Avanzados** (3-5 días)
Métricas derivadas estilo NBA Advanced Stats

---

## 📈 NIVEL 1: Métricas Avanzadas Básicas

### 1.1 **Efectividad de Tiro (Shooting)**

```python
# ACTUAL: Solo contamos intentos
tiros_3 = 15  # intentos

# MEJORADO: Tracking de resultados
class ShootingStats:
    # Por tipo de tiro
    jump_shot_attempts: int      # Intentos de 3 puntos
    jump_shot_makes: int         # Anotados ✅
    jump_shot_misses: int        # Fallados ❌
    jump_shot_pct: float         # % efectividad

    layup_attempts: int          # Intentos layup/mate
    layup_makes: int
    layup_misses: int
    layup_pct: float

    # Totales
    total_fga: int               # Field Goal Attempts
    total_fgm: int               # Field Goals Made
    fg_pct: float                # FG%

    # Puntos estimados (sin TL)
    points_from_3pt: int         # 3 × makes
    points_from_2pt: int         # 2 × layup makes
    estimated_points: int        # Total
```

**Implementación:**
- Detectar `ball-in-basket` cerca temporal de `player-jump-shot` → make
- Si no hay `ball-in-basket` en ventana → miss

### 1.2 **Defensa**

```python
class DefensiveStats:
    blocks: int                  # Tapones (player-shot-block)
    steals: int                  # Robos (ball-in-possession perdido)

    # Métricas defensivas derivadas
    defensive_possessions: int   # Posesiones defendidas
    opponent_fg_contested: int   # Tiros rivales contestados
```

### 1.3 **Posesión y Manejo de Balón**

```python
class BallHandlingStats:
    # ACTUAL
    possession_time_s: float     # Tiempo con balón

    # MEJORADO
    possession_count: int        # Nº de posesiones
    avg_possession_duration: float  # Duración promedio posesión

    # Turnovers
    turnovers: int               # Pérdidas de balón
    turnover_rate: float         # Turnovers / 100 posesiones

    # Asistencias (próximamente)
    potential_assists: int       # Pases antes de canasta
```

### 1.4 **Actividad en Pista**

```python
class ActivityStats:
    # Tiempo
    time_on_court_s: float       # Tiempo visible
    time_on_bench_s: float       # Tiempo en banquillo
    substitutions: int           # Cambios

    # Intensidad
    high_intensity_actions: int  # Layups + blocks + steals
    action_rate: float           # Acciones por minuto
```

---

## 🗺️ NIVEL 2: Métricas Espaciales y de Movimiento

**Requiere:** Homografía calibrada + posiciones transformadas

### 2.1 **Zonas de Tiro (Shot Chart Analytics)**

```python
class ShotZoneStats:
    # División de cancha en zonas (FIBA/NBA)
    zones = {
        'paint': ZoneStats,           # Zona pintada
        'mid_range': ZoneStats,        # Tiro medio
        'left_corner_3': ZoneStats,    # Esquina izquierda
        'right_corner_3': ZoneStats,   # Esquina derecha
        'top_3': ZoneStats,            # Perímetro superior
        'left_wing_3': ZoneStats,      # Lateral izquierdo
        'right_wing_3': ZoneStats,     # Lateral derecho
    }

class ZoneStats:
    attempts: int                 # Intentos desde zona
    makes: int                    # Anotados
    fg_pct: float                 # % efectividad
    expected_value: float         # Valor esperado por tiro
    hotspot_score: float          # Puntuación zona caliente (0-100)
```

**Zonas FIBA Estándar:**

```
        TOP 3PT
    ┌─────────────┐
    │   LEFT  RIGHT│  WING 3PT
    │             │
    │   MID-RANGE │
    │             │
    │   ┌──────┐  │
    │   │PAINT │  │
    │   └──────┘  │
    │             │
LEFT │             │ RIGHT
CORNER│           │ CORNER
    └─────────────┘
        BASELINE
```

### 2.2 **Movimiento y Distancia**

```python
class MovementStats:
    # Distancia
    total_distance_m: float       # Distancia total recorrida
    distance_per_min: float       # m/min

    # Velocidad
    avg_speed_mps: float          # Velocidad promedio (m/s)
    max_speed_mps: float          # Velocidad máxima
    sprint_count: int             # Nº de sprints (>5 m/s)
    sprint_distance_m: float      # Distancia en sprint

    # Aceleraciones
    accelerations: int            # Cambios de velocidad
    decelerations: int

    # Por zonas
    time_in_paint_s: float        # Tiempo en zona pintada
    time_in_3pt_zone_s: float     # Tiempo en perímetro
    time_in_backcourt_s: float    # Tiempo en defensa
```

**Cálculo:**
```python
# De posiciones consecutivas
positions_df = [
    {'frame': 0, 'x': 5.0, 'y': 7.5, 't': 0.0},
    {'frame': 10, 'x': 8.0, 'y': 10.2, 't': 1.0},
]

distance = sqrt((x2-x1)² + (y2-y1)²)  # metros
speed = distance / (t2 - t1)           # m/s
```

### 2.3 **Heatmap Analytics**

```python
class HeatmapStats:
    # Mapa de densidad
    heatmap_matrix: np.ndarray    # 28x15 (FIBA court)

    # Zonas más frecuentadas
    primary_zone: str             # Zona principal
    secondary_zone: str           # Zona secundaria

    # Cobertura
    court_coverage_pct: float     # % de cancha cubierto
    unique_positions: int         # Posiciones únicas

    # Patrones
    offensive_tendency: str       # "perimeter" / "paint" / "balanced"
    defensive_position: str       # "help-side" / "on-ball" / "zone"
```

---

## 📊 NIVEL 3: Analytics Avanzados (NBA-Style)

### 3.1 **Advanced Metrics (Inspirados en NBA)**

```python
class AdvancedStats:
    # Eficiencia
    player_efficiency_rating: float  # PER (fórmula simplificada)
    true_shooting_pct: float         # TS% = Pts / (2 × TSA)
    effective_fg_pct: float          # eFG% = (FG + 0.5 × 3P) / FGA

    # Ritmo
    pace: float                      # Posesiones por 48 min
    usage_rate: float                # % posesiones usadas

    # Impacto
    plus_minus: int                  # +/- estimado (próximamente)
    impact_score: float              # Puntuación impacto (0-100)
```

### 3.2 **Shot Quality Metrics**

```python
class ShotQualityStats:
    # Selección de tiro
    contested_shots: int             # Tiros contestados
    open_shots: int                  # Tiros abiertos
    open_shot_pct: float             # % tiros abiertos

    # Calidad de tiro
    avg_shot_distance: float         # Distancia promedio al aro
    shot_difficulty: float           # Dificultad (0-100)
    expected_fg_pct: float           # FG% esperado por zona
    fg_pct_differential: float       # Real vs Esperado
```

### 3.3 **Temporal Analytics**

```python
class TemporalStats:
    # Por cuarto/periodo
    stats_by_quarter: Dict[int, PlayerStats]

    # Fatiga
    performance_decay: float         # Decaimiento rendimiento
    fourth_quarter_efficiency: float # Eficiencia Q4

    # Clutch (últimos 5 min)
    clutch_attempts: int
    clutch_makes: int
    clutch_fg_pct: float
```

### 3.4 **Team Synergy (Próximamente)**

```python
class TeamStats:
    # Cuando este jugador está en pista
    team_fg_pct_with_player: float
    team_fg_pct_without_player: float

    # Posesiones
    offensive_rating: float          # Puntos / 100 posesiones
    defensive_rating: float          # Puntos rivales / 100 pos.
    net_rating: float                # Off - Def
```

---

## 🛠️ IMPLEMENTACIÓN

### Archivo: `APP/stats/advanced_calculator.py`

```python
"""
Advanced basketball statistics calculator.

Levels:
1. Basic Advanced (uses all RF-DETR classes)
2. Spatial (requires homography)
3. NBA-style analytics
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import numpy as np
import pandas as pd


@dataclass
class ShootingStats:
    """Shooting statistics with make/miss tracking."""

    jump_shot_attempts: int = 0
    jump_shot_makes: int = 0
    jump_shot_misses: int = 0

    layup_attempts: int = 0
    layup_makes: int = 0
    layup_misses: int = 0

    @property
    def jump_shot_pct(self) -> float:
        if self.jump_shot_attempts == 0:
            return 0.0
        return (self.jump_shot_makes / self.jump_shot_attempts) * 100

    @property
    def layup_pct(self) -> float:
        if self.layup_attempts == 0:
            return 0.0
        return (self.layup_makes / self.layup_attempts) * 100

    @property
    def total_fga(self) -> int:
        return self.jump_shot_attempts + self.layup_attempts

    @property
    def total_fgm(self) -> int:
        return self.jump_shot_makes + self.layup_makes

    @property
    def fg_pct(self) -> float:
        if self.total_fga == 0:
            return 0.0
        return (self.total_fgm / self.total_fga) * 100

    @property
    def estimated_points(self) -> int:
        return (self.jump_shot_makes * 3) + (self.layup_makes * 2)


@dataclass
class DefensiveStats:
    """Defensive statistics."""

    blocks: int = 0
    steals: int = 0
    defensive_possessions: int = 0

    @property
    def defensive_actions(self) -> int:
        return self.blocks + self.steals


@dataclass
class MovementStats:
    """Movement and distance statistics (requires homography)."""

    total_distance_m: float = 0.0
    avg_speed_mps: float = 0.0
    max_speed_mps: float = 0.0
    sprint_count: int = 0

    @property
    def distance_per_min(self) -> float:
        # Calculated from time_on_court
        pass


@dataclass
class ShotZoneStats:
    """Statistics for a specific shot zone."""

    attempts: int = 0
    makes: int = 0

    @property
    def fg_pct(self) -> float:
        if self.attempts == 0:
            return 0.0
        return (self.makes / self.attempts) * 100

    @property
    def expected_value(self) -> float:
        """Expected points per shot from this zone."""
        return self.fg_pct / 100 * (3 if '3' in zone_name else 2)


@dataclass
class AdvancedPlayerStats:
    """Complete advanced statistics for a player."""

    track_id: str

    # Basic (existing)
    time_on_court_s: float
    possession_time_s: float

    # Shooting (Level 1)
    shooting: ShootingStats

    # Defense (Level 1)
    defense: DefensiveStats

    # Movement (Level 2 - requires homography)
    movement: Optional[MovementStats] = None

    # Shot zones (Level 2 - requires homography)
    shot_zones: Optional[Dict[str, ShotZoneStats]] = None

    # Advanced metrics (Level 3)
    player_efficiency_rating: Optional[float] = None
    true_shooting_pct: Optional[float] = None


def detect_makes_and_misses(
    raw_df: pd.DataFrame,
    shot_actions_df: pd.DataFrame,
    temporal_window: int = 30  # frames (~1 second at 30fps)
) -> pd.DataFrame:
    """
    Determine if a shot was made or missed.

    Logic:
    - For each shot (player-jump-shot or player-layup-dunk)
    - Look for 'ball-in-basket' in next N frames
    - If found → make
    - If not found → miss

    Args:
        raw_df: Raw detections with ball-in-basket
        shot_actions_df: Shot actions (jump-shot, layup)
        temporal_window: Frames to look ahead

    Returns:
        DataFrame with columns [track_id, shot_type, made, frame_idx]
    """
    basket_detections = raw_df[
        raw_df['class_name'] == 'ball-in-basket'
    ]['frame_idx'].values

    results = []

    for _, shot in shot_actions_df.iterrows():
        shot_frame = shot['frame_idx']
        shot_type = shot['class_name']
        track_id = shot['track_id']

        # Look for basket in next window
        made = any(
            shot_frame < basket_frame <= shot_frame + temporal_window
            for basket_frame in basket_detections
        )

        results.append({
            'track_id': track_id,
            'shot_type': shot_type,
            'made': made,
            'frame_idx': shot_frame
        })

    return pd.DataFrame(results)


def calculate_shooting_stats(
    shot_results_df: pd.DataFrame,
    track_id: str
) -> ShootingStats:
    """Calculate shooting statistics for a player."""

    player_shots = shot_results_df[shot_results_df['track_id'] == track_id]

    stats = ShootingStats()

    # Jump shots (3-pointers)
    jump_shots = player_shots[player_shots['shot_type'] == 'player-jump-shot']
    stats.jump_shot_attempts = len(jump_shots)
    stats.jump_shot_makes = jump_shots['made'].sum()
    stats.jump_shot_misses = stats.jump_shot_attempts - stats.jump_shot_makes

    # Layups
    layups = player_shots[player_shots['shot_type'] == 'player-layup-dunk']
    stats.layup_attempts = len(layups)
    stats.layup_makes = layups['made'].sum()
    stats.layup_misses = stats.layup_attempts - stats.layup_makes

    return stats


def calculate_defensive_stats(
    actions_df: pd.DataFrame,
    track_id: str
) -> DefensiveStats:
    """Calculate defensive statistics."""

    player_actions = actions_df[actions_df['track_id'] == track_id]

    stats = DefensiveStats()

    # Blocks
    stats.blocks = len(player_actions[
        player_actions['class_name'] == 'player-shot-block'
    ])

    # Steals (próximamente - requiere análisis de cambios de posesión)
    # stats.steals = ...

    return stats


def calculate_movement_stats(
    positions_df: pd.DataFrame,
    track_id: str,
    video_fps: float
) -> MovementStats:
    """
    Calculate movement statistics from court positions.

    Requires homography calibration.
    """
    player_pos = positions_df[positions_df['track_id'] == track_id].sort_values('frame_idx')

    if len(player_pos) < 2:
        return MovementStats()

    stats = MovementStats()

    # Calculate distances between consecutive positions
    distances = []
    speeds = []

    for i in range(len(player_pos) - 1):
        curr = player_pos.iloc[i]
        next_pos = player_pos.iloc[i + 1]

        # Euclidean distance in meters
        dist = np.sqrt(
            (next_pos['court_x'] - curr['court_x'])**2 +
            (next_pos['court_y'] - curr['court_y'])**2
        )

        # Time delta
        time_delta = (next_pos['frame_idx'] - curr['frame_idx']) / video_fps

        if time_delta > 0:
            speed = dist / time_delta  # m/s

            distances.append(dist)
            speeds.append(speed)

    stats.total_distance_m = sum(distances)
    stats.avg_speed_mps = np.mean(speeds) if speeds else 0.0
    stats.max_speed_mps = max(speeds) if speeds else 0.0

    # Sprints (velocidad > 5 m/s)
    stats.sprint_count = sum(1 for s in speeds if s > 5.0)

    return stats


def calculate_shot_zones(
    positions_df: pd.DataFrame,
    shot_results_df: pd.DataFrame,
    track_id: str
) -> Dict[str, ShotZoneStats]:
    """
    Calculate shot statistics by court zone.

    Zones based on FIBA court (28m x 15m).
    """
    ZONES = {
        'paint': {'x': (0, 5.8), 'y': (3.25, 11.75)},  # 3-second area
        'mid_range': {'x': (5.8, 6.75), 'y': (0, 15)},
        'left_corner_3': {'x': (6.75, 28), 'y': (0, 2.25)},
        'right_corner_3': {'x': (6.75, 28), 'y': (12.75, 15)},
        'top_3': {'x': (6.75, 28), 'y': (4, 11)},
        'left_wing_3': {'x': (6.75, 28), 'y': (2.25, 4)},
        'right_wing_3': {'x': (6.75, 28), 'y': (11, 12.75)},
    }

    player_shots = shot_results_df[shot_results_df['track_id'] == track_id]

    zone_stats = {zone: ShotZoneStats() for zone in ZONES}

    for _, shot in player_shots.iterrows():
        # Find position at shot frame
        pos = positions_df[
            (positions_df['track_id'] == track_id) &
            (positions_df['frame_idx'] == shot['frame_idx'])
        ]

        if len(pos) == 0:
            continue

        x, y = pos.iloc[0]['court_x'], pos.iloc[0]['court_y']

        # Determine zone
        for zone_name, bounds in ZONES.items():
            if (bounds['x'][0] <= x < bounds['x'][1] and
                bounds['y'][0] <= y < bounds['y'][1]):

                zone_stats[zone_name].attempts += 1
                if shot['made']:
                    zone_stats[zone_name].makes += 1
                break

    return zone_stats


def calculate_advanced_player_stats(
    tracked_df: pd.DataFrame,
    raw_df: pd.DataFrame,
    positions_df: Optional[pd.DataFrame],
    video_fps: float
) -> List[AdvancedPlayerStats]:
    """
    Calculate complete advanced statistics for all players.

    Args:
        tracked_df: Tracked detections
        raw_df: Raw detections (for actions)
        positions_df: Court positions (optional, requires homography)
        video_fps: Video FPS

    Returns:
        List of AdvancedPlayerStats
    """
    from .calculator import associate_actions_with_tracks, deduplicate_consecutive_actions

    # Associate actions
    actions = associate_actions_with_tracks(raw_df, tracked_df)
    unique_actions = deduplicate_consecutive_actions(actions)

    # Detect makes/misses
    shot_actions = unique_actions[
        unique_actions['class_name'].isin(['player-jump-shot', 'player-layup-dunk'])
    ]
    shot_results = detect_makes_and_misses(raw_df, shot_actions)

    # Calculate stats per player
    all_stats = []

    for track_id in tracked_df['track_id'].unique():
        # Basic time metrics
        player_frames = tracked_df[tracked_df['track_id'] == track_id]
        time_on_court = (
            player_frames['timestamp_s'].max() -
            player_frames['timestamp_s'].min()
        )

        # Possession time
        possessions = unique_actions[
            (unique_actions['track_id'] == track_id) &
            (unique_actions['class_name'] == 'player-in-possession')
        ]
        possession_time = sum(
            (p['last_frame'] - p['first_frame'] + 1) / video_fps
            for _, p in possessions.iterrows()
        )

        # Level 1: Shooting & Defense
        shooting = calculate_shooting_stats(shot_results, track_id)
        defense = calculate_defensive_stats(unique_actions, track_id)

        # Level 2: Movement & Zones (if homography available)
        movement = None
        shot_zones = None

        if positions_df is not None:
            movement = calculate_movement_stats(positions_df, track_id, video_fps)
            shot_zones = calculate_shot_zones(positions_df, shot_results, track_id)

        # Level 3: Advanced metrics
        per = calculate_player_efficiency_rating(shooting, defense, time_on_court)
        ts_pct = calculate_true_shooting_pct(shooting)

        stats = AdvancedPlayerStats(
            track_id=track_id,
            time_on_court_s=time_on_court,
            possession_time_s=possession_time,
            shooting=shooting,
            defense=defense,
            movement=movement,
            shot_zones=shot_zones,
            player_efficiency_rating=per,
            true_shooting_pct=ts_pct
        )

        all_stats.append(stats)

    return all_stats


def calculate_player_efficiency_rating(
    shooting: ShootingStats,
    defense: DefensiveStats,
    time_on_court_s: float
) -> float:
    """
    Simplified Player Efficiency Rating (PER).

    Formula adaptada para nuestros datos disponibles.
    """
    if time_on_court_s == 0:
        return 0.0

    # Positive actions
    points = shooting.estimated_points
    blocks = defense.blocks

    # Negative actions
    missed_shots = shooting.jump_shot_misses + shooting.layup_misses

    # Simplified PER
    per = (points + blocks - missed_shots) / (time_on_court_s / 60)

    return max(0.0, per)


def calculate_true_shooting_pct(shooting: ShootingStats) -> float:
    """
    True Shooting Percentage.

    TS% = Points / (2 × (FGA + 0.44 × FTA))

    Sin tiros libres, usamos FGA solamente.
    """
    if shooting.total_fga == 0:
        return 0.0

    points = shooting.estimated_points
    tsa = 2 * shooting.total_fga  # True Shooting Attempts

    return (points / tsa) * 100
```

---

## 📦 ESTRUCTURA DE ARCHIVOS

```
APP/stats/
├── __init__.py
├── calculator.py                # EXISTENTE - Básico
├── advanced_calculator.py       # NUEVO - Niveles 1-3
├── zones.py                     # NUEVO - Definiciones de zonas
└── metrics.py                   # NUEVO - Fórmulas métricas avanzadas
```

---

## 🎯 ROADMAP DE IMPLEMENTACIÓN

### **Fase 1: Efectividad de Tiro** (1-2 días)
- [x] Detectar makes/misses con `ball-in-basket`
- [x] `ShootingStats` class
- [x] `calculate_shooting_stats()`
- [x] Actualizar visualizaciones con FG%

### **Fase 2: Defensa y Actividad** (1 día)
- [x] `DefensiveStats` class
- [x] Tracking de `player-shot-block`
- [x] Métricas de actividad

### **Fase 3: Métricas Espaciales** (2-3 días)
- [ ] `MovementStats` - distancia, velocidad
- [ ] Shot zones FIBA
- [ ] Heatmap analytics

### **Fase 4: Advanced Metrics** (2-3 días)
- [ ] PER (Player Efficiency Rating)
- [ ] True Shooting %
- [ ] Usage Rate
- [ ] Impact Score

### **Fase 5: Integración UI** (1-2 días)
- [ ] Actualizar Dashboard Streamlit
- [ ] Gráficos interactivos de zonas
- [ ] Comparativas jugadores
- [ ] Exportación PDF con stats avanzados

---

## 📊 OUTPUTS MEJORADOS

### CSV Exportado (Nivel 1)

```csv
track_id,time_on_court_s,possession_time_s,fga,fgm,fg_pct,3pa,3pm,3p_pct,layup_a,layup_m,layup_pct,points,blocks,steals
P1,1245.5,142.3,15,10,66.7,8,5,62.5,7,5,71.4,25,2,1
P2,1103.2,98.7,12,7,58.3,6,3,50.0,6,4,66.7,17,1,0
...
```

### Dashboard Actualizado

```
📊 PLAYER STATISTICS

Track P1 - 20:45 on court
├── SHOOTING
│   ├── FG: 10/15 (66.7%)
│   ├── 3PT: 5/8 (62.5%)
│   ├── 2PT: 5/7 (71.4%)
│   └── Points: 25 pts
│
├── DEFENSE
│   ├── Blocks: 2
│   └── Steals: 1
│
├── SHOT ZONES (con homografía)
│   ├── Paint: 3/4 (75.0%)
│   ├── Top 3: 2/4 (50.0%)
│   └── Hotspot: Left Wing 3
│
└── ADVANCED
    ├── PER: 18.5
    ├── TS%: 68.2%
    └── Impact: 85/100
```

---

## 💡 BENEFICIOS

### Para el Staff Técnico

1. **Decisiones basadas en datos**
   - ¿Quién es más efectivo desde cada zona?
   - ¿Quién defiende mejor?
   - ¿Quién debe tirar en momentos clave?

2. **Scouting oponentes**
   - Zonas calientes de rivales
   - Patrones de movimiento
   - Tendencias defensivas

3. **Desarrollo de jugadores**
   - Identificar áreas de mejora
   - Tracking de progreso temporal
   - Comparación con benchmarks

### Para el Proyecto

1. **Diferenciación**
   - Nivel NBA/Euroleague analytics
   - No solo "conteo de tiros"

2. **Valor comercial**
   - Datos accionables
   - Informes profesionales
   - ROI medible

3. **Escalabilidad**
   - Base para ML futuro
   - Predicción de rendimiento
   - Recomendaciones automáticas

---

## 🎯 MÉTRICAS DE ÉXITO

- [ ] **Nivel 1**: FG% real, no solo intentos
- [ ] **Nivel 2**: Shot charts por zona
- [ ] **Nivel 3**: PER y TS% calculados
- [ ] **Validación**: Comparar con stats oficiales ACB

---

## 📚 REFERENCIAS

- **NBA Advanced Stats**: https://www.nba.com/stats/help/glossary
- **Basketball Reference**: https://www.basketball-reference.com/about/glossary.html
- **FIBA Court Dimensions**: https://www.fiba.basketball/equipment-and-venue.pdf
- **PER Formula**: https://www.basketball-reference.com/about/per.html

---

**RESUMEN:** Pasar de 4 métricas básicas → 30+ métricas avanzadas en 3 niveles progresivos
