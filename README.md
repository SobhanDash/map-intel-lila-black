# LILA BLACK — Map Intel Tool

A Level Designer–focused telemetry visualization tool for LILA BLACK.

## Setup

```bash
# 1. Clone / unzip this folder
cd lila_tool

# 2. Install dependencies
pip install -r requirements.txt

# 3. Place your data
#    player_data/
#      February_10/   ← parquet files go here
#      February_11/
#      ...
#    minimaps/
#      AmbroseValley_Minimap.png   ← already included
#      GrandRift_Minimap.png
#      Lockdown_Minimap.jpg

# 4. Run
streamlit run app.py
```

The tool works **without** `player_data/` — it will automatically run in **Demo Mode** with synthetic data so you can evaluate the UI immediately.

## Features

| Feature | Details |
|---|---|
| Map overlay | Minimap as Plotly background, events in correct pixel coordinates |
| Event markers | 8 event types, distinct colours + symbols |
| Heatmap | Kernel-density contour overlay — kills, deaths, loot, storm |
| Player paths | Movement trails per player (up to 30, for performance) |
| Filters | Map, date, event type, human/bot, match ID |
| Timeline slider | Scrub through a match chronologically |
| Stats bar | Live event count, K/D ratio, unique players |
| Raw table | Expandable data table with 500-row preview |

## Deploy to Streamlit Cloud

1. Push to a GitHub repo (include `requirements.txt`)
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect repo → select `app.py` → Deploy
4. Share the URL

## File Structure

```
lila_tool/
├── app.py                 ← Main Streamlit app
├── data_loader.py         ← Parquet loading + day aggregation
├── coordinate_utils.py    ← World → pixel coordinate conversion
├── requirements.txt
├── ARCHITECTURE.md
├── README.md
└── minimaps/
    ├── AmbroseValley_Minimap.png
    ├── GrandRift_Minimap.png
    └── Lockdown_Minimap.jpg
```
