# LILA BLACK — Map Intel Tool

Interactive telemetry visualization tool for exploring player behavior in **LILA BLACK** maps.
Designed for **Level Designers** to quickly understand movement patterns, combat hotspots, and underused map areas.

The tool transforms raw gameplay telemetry into an interactive **map intelligence dashboard** with filters, heatmaps, and timeline playback.

---

# Overview

Game telemetry is often difficult to interpret when presented as raw tables.
This tool converts **raw Parquet gameplay logs** into a **visual map interface** that allows designers to see exactly how players move, fight, and interact with the environment.

It answers questions like:

* Where do most fights happen?
* Which areas of the map are ignored?
* Where are players dying to the storm?
* How do players move across the map over time?

All interactions happen directly in the browser with no additional setup.

---

# Features

## Interactive Map Visualization

* Displays player events directly on top of the minimap.
* Zoom, pan, and hover to inspect individual events.

## Event Markers

Visual markers for key gameplay events:

| Event         | Meaning            |
| ------------- | ------------------ |
| Position      | Player movement    |
| BotPosition   | Bot movement       |
| Kill          | Human player kill  |
| Killed        | Human player death |
| BotKill       | Bot kill           |
| BotKilled     | Bot death          |
| Loot          | Loot pickup        |
| KilledByStorm | Storm elimination  |

Each event type has a distinct color, size, and marker style.

---

## Heatmap Mode

Visualizes high-density areas for:

* Combat hotspots
* Loot zones
* Storm deaths
* High traffic player routes

Helps Level Designers quickly identify:

* Overcrowded areas
* Underutilized map zones

---

## Player Path Mode

Reconstructs player movement paths across the map.

Useful for analyzing:

* Rotation paths
* Escape routes
* Camping areas
* Engagement locations

Paths can be filtered by player type and match.

---

## Timeline Playback

A timeline slider allows replaying a match over time.

Designers can scrub through the timeline to see:

* Where fights start
* How players move through zones
* When eliminations occur

---

## Advanced Filters

### Map Selection

Switch between available maps:

* AmbroseValley
* GrandRift
* Lockdown

### Event Type Filters

Enable or disable specific event categories.

### Player Type

Filter by:

* All players
* Humans only
* Bots only

### Match Filter

Focus analysis on a single match.

---

# Architecture

## Tech Stack

| Layer            | Technology                | Purpose                                                   |
| ---------------- | ------------------------- | --------------------------------------------------------- |
| UI Framework     | Streamlit                 | Fast browser-based interface without frontend development |
| Visualization    | Plotly                    | Interactive map rendering with event overlays             |
| Data Processing  | Pandas                    | Filtering and transformation                              |
| Parquet I/O      | PyArrow                   | Efficient telemetry loading                               |
| Image Processing | Pillow                    | Minimap loading and conversion                            |
| Hosting          | Streamlit Community Cloud | Instant deployment with shareable URL                     |

---

# Data Pipeline

Telemetry files are stored as Parquet logs.

```
player_data/{day}/*.nakama-0
        │
        ▼
PyArrow (pq.read_table)
        │
        ▼
Raw DataFrame
        │
        ▼
Decode bytes → strings
Cast coordinates → float
Detect bot users
        │
        ▼
Filtering
(map, event, player type, match)
        │
        ▼
World → Pixel conversion
        │
        ▼
Plotly figure rendering
        │
        ▼
Streamlit interface
```

---

# Coordinate Mapping

Game world coordinates must be translated to minimap coordinates.

```
u = (x - origin_x) / scale
v = (z - origin_z) / scale

pixel_x = u * 1024
pixel_y = (1 - v) * 1024
```

This ensures that **telemetry points align perfectly with the minimap image**.

The visualization always operates in **0–1024 coordinate space**, regardless of the original image resolution.

---

# Map Configuration

| Map           | Scale | Origin X | Origin Z |
| ------------- | ----- | -------- | -------- |
| AmbroseValley | 900   | −370     | −473     |
| GrandRift     | 581   | −290     | −290     |
| Lockdown      | 1000  | −500     | −500     |

---

# Trade-offs

## Streamlit vs Custom Frontend

Streamlit allows rapid development and deployment but provides less UI control compared to frameworks like React.

For this internal tool, speed and simplicity were prioritized.

---

## Plotly vs Map Libraries

Plotly was chosen instead of mapping libraries (Leaflet/Folium) because the maps are **not geospatial**.

Plotly's `layout_image` allows arbitrary images to act as coordinate backgrounds.

---

## Single-Day Loading

The default mode loads a single day of telemetry to keep startup under 2 seconds.

Loading the full dataset (~89K rows) takes ~3–4 seconds.

Future improvements could use **DuckDB** for large-scale datasets.

---

# Future Improvements

Planned enhancements include:

### DuckDB Query Engine

Allow interactive queries across millions of telemetry rows without loading everything into memory.

### Animated Match Replay

Add a play button to animate the timeline and automatically replay matches.

### Zone Annotation Tools

Allow designers to draw regions on the map and compute statistics like:

* Kill density per zone
* Player traffic per zone

### Player Comparison Mode

Compare two players' movement paths side-by-side.

### WebGL Rendering

Switch to deck.gl / pydeck for high-performance rendering of millions of points.

### Match Summary Dashboard

Automatically generate per-match insights:

* Kill leader
* Most contested zone
* Survival time statistics

---

# Repository Structure

```
lila_tool/
├── app.py
├── data_loader.py
├── coordinate_utils.py
├── test_cases.py
├── requirements.txt
├── ARCHITECTURE.md
└── minimaps/
    ├── AmbroseValley_Minimap.png
    ├── GrandRift_Minimap.png
    └── Lockdown_Minimap.jpg
```

---

# Installation

Clone the repository:

```
git clone https://github.com/SobhanDash/map-intel-lila-black
cd map-intel-lila-black
```

Install dependencies:

```
pip install -r requirements.txt
```

Run the application:

```
streamlit run app.py
```

---

# Data Setup

Telemetry files should be placed in:

```
player_data/
    February_10/
    February_11/
    February_12/
```

Each folder should contain Parquet telemetry logs.

The tool automatically detects available days.

---

# Running Tests

Unit tests validate coordinate conversion and key pipeline logic.

Run tests with:

```
python test_cases.py
```

All tests are self-contained and require only:

* pandas
* numpy

---

# Deployment

The tool is hosted using **Streamlit Community Cloud**.

Deployment steps:

1. Push repository to GitHub
2. Connect repo in Streamlit Cloud
3. Select `app.py` as entry point
4. App becomes publicly accessible via URL

---

# Project Links

Repository
https://github.com/SobhanDash/map-intel-lila-black

Hosted App
https://map-intel-lilablack.streamlit.app/

---

# Author

Sobhan Dash

Product Management Candidate — Game Analytics & Data Tools
