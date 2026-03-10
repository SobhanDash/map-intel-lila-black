# LILA BLACK — Map Intel Tool
## Architecture Document

---

## 1. Tech Stack & Rationale

| Layer | Choice | Why |
|---|---|---|
| **UI Framework** | Streamlit | Fastest path from Python data to a shareable browser tool. No separate frontend/backend split — a Level Designer can open it without any local setup. |
| **Visualisation** | Plotly `graph_objects` | `add_layout_image` renders the minimap as a data-coordinate background so scatter/heatmap traces land exactly on the map. Full zoom, pan, and hover out of the box. |
| **Data I/O** | PyArrow + Pandas | Native Parquet reading with zero configuration. Pandas handles all filtering, grouping, and coordinate transforms. |
| **Image handling** | Pillow (PIL) | Loads PNG/JPG minimaps and converts to RGBA for Plotly compatibility. |
| **Hosting** | Streamlit Community Cloud | Free, one-click deploy from GitHub. Produces a shareable URL in under two minutes with no infrastructure to manage. |
| **Language** | Python 3.9 | Matches the target environment; all dependencies available on the same version. |

---

## 2. Data Flow

```
player_data/{day}/*.nakama-0
        │
        ▼  PyArrow — pq.read_table()
   Raw DataFrame (bytes columns, float32 coords)
        │
        ▼  Decode + Cast
           • All object/binary columns → UTF-8 string  (map_id and event are bytes in parquet-go output)
           • x, y, z → float64
           • user_id.isdigit() → is_bot boolean
           • Cached with @st.cache(allow_output_mutation=True)
        │
        ▼  Filter  (.copy() at every step — never mutates the cache)
           • map_id == selected map
           • event in selected event types
           • is_bot filtered by player type
           • match_id (optional)
        │
        ▼  Timeline slider
           • ts converted to Unix epoch integers
           • rows where ts ≤ slider value kept
           • Always visible; range auto-adjusts to current dataset
        │
        ▼  compute_pixels()
           u = (x − origin_x) / scale
           v = (z − origin_z) / scale
           pixel_x = u × 1024
           pixel_y = (1 − v) × 1024    ← Y-flipped (image origin is top-left)
        │
        ▼  Plotly Figure
           1. update_layout() — lock xaxis/yaxis to [0, 1024] FIRST
           2. add_layout_image() — minimap anchored to those axes
           3. add_trace() — scatter/heatmap/lines on top
           (Step 1 before Step 2 is critical — if axes are set after the image,
            Plotly auto-scales to the scatter data and the image floats off-map)
        │
        ▼  st.plotly_chart() → Browser
```

**Map configs (world → UV → pixel):**

| Map | Scale | Origin X | Origin Z |
|---|---|---|---|
| AmbroseValley | 900 | −370 | −473 |
| GrandRift | 581 | −290 | −290 |
| Lockdown | 1000 | −500 | −500 |

---

## 3. Trade-offs

**Streamlit over a custom React app.**
Ships a working tool in hours vs. days. Trade-off is less UI flexibility and a fixed rendering pipeline — acceptable given the 5-day deadline and the internal audience.

**Single-day load by default.**
Keeps startup under 2 seconds. The full 89K-row dataset adds ~3–4 s. DuckDB would handle this better at scale without the load-everything-into-RAM approach.

**Timeline slider is always visible — not gated behind a match filter.**
Makes it immediately discoverable. Works at any scope: full day, filtered event type, or single match. Trade-off is the slider range is wide on a full day, so fine-grained scrubbing is most useful when a match is also selected.

**Plotly `layout_image` over Folium/Leaflet.**
Handles arbitrary image backgrounds natively — no tile server, no geo-projection, no coordinate system conversion. Trade-off is performance: Plotly starts feeling sluggish above ~50K scatter points. Position events are off by default to stay well below this.

**Row-by-row coordinate conversion (`iterrows`).**
Explicit and NaN-safe — essential during debugging when coordinates were silently wrong. Now that the data is confirmed clean, this could be vectorised with NumPy for a 20–50× speed-up.

**`@st.cache(allow_output_mutation=True)`.**
Required for Streamlit 1.12 compatibility. Newer versions use `@st.cache_data` which is stricter and would be preferred on an updated install.

---

## 4. What I'd Do Differently With More Time

- **DuckDB backend** — query Parquet files directly without loading into RAM; handles hundreds of millions of rows with sub-second filter response.
- **Vectorised coordinate conversion** — replace `iterrows` with NumPy array ops for a 20–50× speed-up on large datasets.
- **Animated auto-play** — a Play button that automatically advances the timeline slider frame-by-frame so a Level Designer can watch a full match unfold without manual dragging.
- **Zone annotations** — let Level Designers draw polygons on the map and instantly see "% of kills inside this zone", exportable as CSV.
- **Player comparison view** — two player UUIDs side by side, paths overlaid on split-screen with a stat delta panel.
- **WebGL scatter via deck.gl/pydeck** — renders 1M+ points at 60fps where Plotly tops out around 50K.
- **Automated match summary cards** — per-match stats on load: kill leader, most contested area, average survival time.
- **CI pipeline** — `test_cases.py` wired into GitHub Actions so coordinate logic is validated on every push.

---

## 5. File Structure

```
lila_tool/
├── app.py                  ← Main Streamlit app (single entry point)
├── data_loader.py          ← Parquet loading + day aggregation (legacy, logic now in app.py)
├── coordinate_utils.py     ← World → pixel conversion (legacy, logic now in app.py)
├── test_cases.py           ← Unit tests — run with: python test_cases.py
├── requirements.txt
├── ARCHITECTURE.md         ← This file
└── minimaps/
    ├── AmbroseValley_Minimap.png
    ├── GrandRift_Minimap.png
    └── Lockdown_Minimap.jpg
```

---

## 6. Running Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Place your data at `player_data/February_10/`, `player_data/February_11/`, etc.
The tool will auto-detect available days on startup.

## Running Tests

```bash
python test_cases.py
```

No extra dependencies beyond numpy and pandas. All 11 tests are self-contained.

---

*Repo: `https://github.com/SobhanDash/map-intel-lila-black/` · Hosted: `https://map-intel-lilablack.streamlit.app/`*