import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import pyarrow.parquet as pq
import os
from PIL import Image

st.set_page_config(
    page_title="LILA BLACK — Map Intel",
    page_icon="🎯",
    layout="wide",
)

# ─── DARK UI STYLING ──────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;600;700&family=Share+Tech+Mono&display=swap');

html, body, [class*="css"] {
    font-family: 'Rajdhani', sans-serif;
    background-color: #0a0b0d;
    color: #c8d0d8;
}
.stApp { background-color: #0a0b0d; }

[data-testid="stSidebar"] {
    background: #0f1115;
    border-right: 1px solid #1e2530;
}
[data-testid="stSidebar"] * { color: #c8d0d8 !important; }

h1 {
    font-family: 'Rajdhani', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: 4px !important;
    text-transform: uppercase;
    color: #e8f0f8 !important;
    font-size: 1.8rem !important;
}

.metric-card {
    background: #0f1520;
    border: 1px solid #1e3048;
    border-left: 3px solid #3a8fc8;
    padding: 12px 16px;
    border-radius: 4px;
}
.metric-label {
    font-size: 0.62rem;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: #5a7a98;
    font-family: 'Share Tech Mono', monospace;
}
.metric-value {
    font-size: 1.6rem;
    font-weight: 700;
    color: #e0eaf4;
    font-family: 'Rajdhani', sans-serif;
    line-height: 1.1;
}
.metric-sub {
    font-size: 0.68rem;
    color: #4a6478;
    font-family: 'Share Tech Mono', monospace;
}

.section-tag {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.62rem;
    letter-spacing: 4px;
    color: #3a7faa;
    text-transform: uppercase;
    margin-bottom: 4px;
}

.stSelectbox label, .stMultiSelect label, .stRadio label,
.stSlider label, .stCheckbox label {
    font-family: 'Share Tech Mono', monospace !important;
    font-size: 0.65rem !important;
    letter-spacing: 2px !important;
    text-transform: uppercase !important;
    color: #5a8aaa !important;
}
div[data-baseweb="select"] > div {
    background: #0f1520 !important;
    border-color: #1e3048 !important;
}
hr { border-color: #1e2530; }
</style>
""", unsafe_allow_html=True)


# ─── CONSTANTS ────────────────────────────────────────────────────────────────
MAP_SIZE = 1024

MAP_CONFIG = {
    "AmbroseValley": {"scale": 900,  "origin_x": -370, "origin_z": -473},
    "GrandRift":     {"scale": 581,  "origin_x": -290, "origin_z": -290},
    "Lockdown":      {"scale": 1000, "origin_x": -500, "origin_z": -500},
}

MINIMAP_FILES = {
    "AmbroseValley": "minimaps/AmbroseValley_Minimap.png",
    "GrandRift":     "minimaps/GrandRift_Minimap.png",
    "Lockdown":      "minimaps/Lockdown_Minimap.jpg",
}

EVENT_COLORS = {
    "Position":      "#4488ff",
    "BotPosition":   "#2255aa",
    "Kill":          "#ff3333",
    "Killed":        "#ff8833",
    "BotKill":       "#cc33ff",
    "BotKilled":     "#8833ff",
    "Loot":          "#33cc77",
    "KilledByStorm": "#ffdd33",
}

EVENT_SIZES = {
    "Position": 3, "BotPosition": 3,
    "Kill": 10, "Killed": 10,
    "BotKill": 8, "BotKilled": 8,
    "Loot": 7, "KilledByStorm": 12,
}

EVENT_SYMBOLS = {
    "Position": "circle", "BotPosition": "circle",
    "Kill": "x", "Killed": "triangle-down",
    "BotKill": "x", "BotKilled": "triangle-down",
    "Loot": "diamond", "KilledByStorm": "star",
}


# ─── DATA LOADING ─────────────────────────────────────────────────────────────
def safe_decode(val):
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    return str(val)


@st.cache(allow_output_mutation=True, show_spinner=False)
def load_folder(folder):
    frames = []
    for fname in os.listdir(folder):
        fpath = os.path.join(folder, fname)
        if not os.path.isfile(fpath):
            continue
        try:
            df = pq.read_table(fpath).to_pandas()
            for col in df.columns:
                if df[col].dtype == object:
                    df[col] = df[col].apply(safe_decode)
            for col in ["x", "y", "z"]:
                if col in df.columns:
                    df[col] = df[col].astype(float)
            frames.append(df)
        except Exception:
            continue

    if not frames:
        return pd.DataFrame()

    result = pd.concat(frames, ignore_index=True)
    result["is_bot"] = result["user_id"].apply(lambda x: str(x).strip().isdigit())
    return result


# ─── COORDINATE CONVERSION ────────────────────────────────────────────────────
def compute_pixels(df):
    df = df.copy()
    px_list, py_list = [], []

    for _, row in df.iterrows():
        cfg = MAP_CONFIG.get(str(row["map_id"]).strip())
        if cfg is None:
            px_list.append(np.nan)
            py_list.append(np.nan)
            continue
        try:
            x, z = float(row["x"]), float(row["z"])
            u = (x - cfg["origin_x"]) / cfg["scale"]
            v = (z - cfg["origin_z"]) / cfg["scale"]
            px_list.append(u * MAP_SIZE)
            py_list.append((1.0 - v) * MAP_SIZE)
        except (TypeError, ValueError):
            px_list.append(np.nan)
            py_list.append(np.nan)

    df["pixel_x"] = px_list
    df["pixel_y"] = py_list
    return df


# ─── HELPERS ──────────────────────────────────────────────────────────────────
def fmt(n):
    if n >= 1000: return f"{n/1000:.1f}K"
    return str(n)

def metric_card(label, value, sub=""):
    sub_html = f'<div class="metric-sub">{sub}</div>' if sub else ""
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        {sub_html}
    </div>""", unsafe_allow_html=True)


# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
DATA_ROOT = "player_data"
days = sorted([
    d for d in os.listdir(DATA_ROOT)
    if os.path.isdir(os.path.join(DATA_ROOT, d))
]) if os.path.isdir(DATA_ROOT) else []

with st.sidebar:
    st.markdown('<div class="section-tag">◈ LILA BLACK</div>', unsafe_allow_html=True)
    st.markdown("## MAP INTEL")
    st.markdown("---")

    if not days:
        st.error("No player_data/ folder found.")
        st.stop()

    st.markdown('<div class="section-tag">▸ Data</div>', unsafe_allow_html=True)
    selected_day = st.selectbox("Date", days)
    map_choice   = st.selectbox("Map", list(MAP_CONFIG.keys()))

    st.markdown("---")
    st.markdown('<div class="section-tag">▸ Filters</div>', unsafe_allow_html=True)
    event_filter = st.multiselect("Event Types", list(EVENT_COLORS.keys()),
                                  default=list(EVENT_COLORS.keys()))
    player_type  = st.radio("Player Type", ["All", "Humans Only", "Bots Only"])
    show_pos     = st.checkbox("Include Movement Events", value=False)

    st.markdown("---")
    st.markdown('<div class="section-tag">▸ View</div>', unsafe_allow_html=True)
    view_mode    = st.radio("Mode", ["Event Markers", "Heatmap", "Player Paths"])

    st.markdown("---")
    st.markdown('<div class="section-tag">▸ Match</div>', unsafe_allow_html=True)
    filter_match = st.checkbox("Filter by specific Match ID")


# ─── LOAD ─────────────────────────────────────────────────────────────────────
with st.spinner(f"Loading {selected_day}..."):
    raw = load_folder(os.path.join(DATA_ROOT, selected_day))

if raw.empty:
    st.error("No data loaded.")
    st.stop()


# ─── FILTER ───────────────────────────────────────────────────────────────────
df = raw[raw["map_id"] == map_choice].copy()

if df.empty:
    st.warning(f"No data for {map_choice}. Available: {raw['map_id'].unique().tolist()}")
    st.stop()

if player_type == "Humans Only":
    df = df[~df["is_bot"]].copy()
elif player_type == "Bots Only":
    df = df[df["is_bot"]].copy()

active = list(event_filter)
if not show_pos:
    active = [e for e in active if e not in ("Position", "BotPosition")]

df = df[df["event"].isin(active)].copy()

if filter_match and not df.empty:
    matches = sorted(df["match_id"].unique())
    chosen  = st.sidebar.selectbox("Match ID", matches)
    df = df[df["match_id"] == chosen].copy()

if df.empty:
    st.warning("No events to display. Adjust filters.")
    st.stop()

# ─── TIMELINE SLIDER — always visible ────────────────────────────────────────
# Shows full day range by default; narrows to match range when a match is selected
try:
    ts_min = int(df["ts"].min().timestamp())
    ts_max = int(df["ts"].max().timestamp())
    if ts_min < ts_max:
        tval = st.slider(
            "⏱  Timeline — drag to watch events unfold over time",
            min_value=ts_min,
            max_value=ts_max,
            value=ts_max,
        )
        df = df[df["ts"].apply(lambda t: int(t.timestamp())) <= tval].copy()
except Exception:
    pass


# ─── COORDINATES ──────────────────────────────────────────────────────────────
df = compute_pixels(df)
df = df.dropna(subset=["pixel_x", "pixel_y"])

if df.empty:
    st.error("No valid coordinates after conversion.")
    st.stop()


# ─── HEADER + STATS ───────────────────────────────────────────────────────────
st.markdown(f"# {map_choice.upper()} — PLAYER INTEL")
st.markdown(f'<div class="section-tag">{selected_day} &nbsp;|&nbsp; {view_mode.upper()} &nbsp;|&nbsp; {player_type.upper()}</div>',
            unsafe_allow_html=True)
st.markdown("")

s1, s2, s3, s4, s5 = st.columns(5)
with s1: metric_card("Events", fmt(len(df)))
with s2: metric_card("Players", fmt(df["user_id"].nunique()))
with s3: metric_card("Bots", fmt(df[df["is_bot"]]["user_id"].nunique()))
with s4: metric_card("Matches", fmt(df["match_id"].nunique()))
kills  = int((df["event"].isin(["Kill", "BotKill"])).sum())
deaths = int((df["event"].isin(["Killed", "BotKilled", "KilledByStorm"])).sum())
with s5: metric_card("K / D", f"{fmt(kills)} / {fmt(deaths)}", f"ratio {kills/max(deaths,1):.2f}")

st.markdown("")


# ─── MAP IMAGE ────────────────────────────────────────────────────────────────
@st.cache(allow_output_mutation=True)
def get_map_image(path):
    return Image.open(path).convert("RGBA")

map_path = MINIMAP_FILES[map_choice]
if not os.path.exists(map_path):
    st.error(f"Minimap not found: {map_path}")
    st.stop()

map_img = get_map_image(map_path)


# ─── FIGURE BASE ──────────────────────────────────────────────────────────────
def make_base_fig(img):
    fig = go.Figure()

    # Set axis ranges FIRST so the image anchors to the correct coordinate space
    fig.update_layout(
        width=760, height=760,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="#0a0b0d",
        plot_bgcolor="#0a0b0d",
        legend=dict(
            bgcolor="rgba(10,12,18,0.88)",
            bordercolor="#1e3048",
            borderwidth=1,
            font=dict(color="#a0b8cc", size=11, family="Share Tech Mono"),
            x=0.01, y=0.99,
        ),
        xaxis=dict(range=[0, MAP_SIZE], showgrid=False, zeroline=False,
                   visible=False, fixedrange=True),
        yaxis=dict(range=[MAP_SIZE, 0], showgrid=False, zeroline=False,
                   visible=False, fixedrange=True),
    )

    # Image placed AFTER axes are locked
    fig.add_layout_image(dict(
        source=img,
        x=0,
        y=MAP_SIZE,
        sizex=MAP_SIZE,
        sizey=MAP_SIZE,
        xref="x",
        yref="y",
        sizing="stretch",
        layer="below",
        opacity=1.0,
    ))

    return fig


# ─── EVENT MARKERS ────────────────────────────────────────────────────────────
if view_mode == "Event Markers":
    fig = make_base_fig(map_img)

    for ev in active:
        sub = df[df["event"] == ev]
        if sub.empty:
            continue
        fig.add_trace(go.Scatter(
            x=sub["pixel_x"].tolist(),
            y=sub["pixel_y"].tolist(),
            mode="markers",
            name=ev,
            marker=dict(
                color=EVENT_COLORS.get(ev, "#fff"),
                size=EVENT_SIZES.get(ev, 6),
                symbol=EVENT_SYMBOLS.get(ev, "circle"),
                opacity=0.45 if ev in ("Position", "BotPosition") else 0.88,
                line=dict(width=0),
            ),
            hovertemplate=f"<b>{ev}</b><br>x=%{{x:.0f}}, y=%{{y:.0f}}<extra></extra>",
        ))


# ─── HEATMAP ──────────────────────────────────────────────────────────────────
elif view_mode == "Heatmap":
    with st.sidebar:
        st.markdown("---")
        heatmap_focus = st.selectbox("Heatmap Focus", [
            "All Events", "Kills", "Deaths", "Loot", "Storm Deaths"
        ])

    hm_map = {
        "All Events":   active,
        "Kills":        ["Kill", "BotKill"],
        "Deaths":       ["Killed", "BotKilled", "KilledByStorm"],
        "Loot":         ["Loot"],
        "Storm Deaths": ["KilledByStorm"],
    }
    hm_df = df[df["event"].isin(hm_map.get(heatmap_focus, active))]

    fig = make_base_fig(map_img)

    if not hm_df.empty:
        fig.add_trace(go.Histogram2dContour(
            x=hm_df["pixel_x"].tolist(),
            y=hm_df["pixel_y"].tolist(),
            colorscale=[
                [0.00, "rgba(0,0,0,0)"],
                [0.15, "rgba(20,80,180,0.18)"],
                [0.40, "rgba(80,180,80,0.38)"],
                [0.65, "rgba(240,180,20,0.58)"],
                [0.85, "rgba(220,60,20,0.75)"],
                [1.00, "rgba(255,20,20,0.90)"],
            ],
            ncontours=20,
            showscale=False,
            line=dict(width=0),
            contours=dict(coloring="fill"),
            name=heatmap_focus,
        ))

    fig.update_layout(showlegend=False)


# ─── PLAYER PATHS ─────────────────────────────────────────────────────────────
elif view_mode == "Player Paths":
    pos_df = raw[
        (raw["map_id"] == map_choice) &
        (raw["event"].isin(["Position", "BotPosition"]))
    ].copy()

    if player_type == "Humans Only":
        pos_df = pos_df[~pos_df["is_bot"]].copy()
    elif player_type == "Bots Only":
        pos_df = pos_df[pos_df["is_bot"]].copy()

    if filter_match and "chosen" in locals():
        pos_df = pos_df[pos_df["match_id"] == chosen].copy()

    pos_df = compute_pixels(pos_df).dropna(subset=["pixel_x", "pixel_y"])
    pos_df = pos_df.sort_values("ts")

    fig = make_base_fig(map_img)

    PALETTE = ["#3a8fc8","#e83c3c","#3cc87a","#f8d83a","#c83ce8",
               "#f87a3a","#3cc8c8","#e83ca0","#8ac83c","#c8a03c"]

    for i, uid in enumerate(pos_df["user_id"].unique()[:30]):
        p = pos_df[pos_df["user_id"] == uid]
        if len(p) < 2:
            continue
        is_bot = p["is_bot"].iloc[0]
        fig.add_trace(go.Scatter(
            x=p["pixel_x"].tolist(),
            y=p["pixel_y"].tolist(),
            mode="lines",
            line=dict(
                color=PALETTE[i % len(PALETTE)],
                width=1.2,
                dash="dot" if is_bot else "solid",
            ),
            opacity=0.55,
            name=str(uid)[:14],
        ))


# ─── RENDER ───────────────────────────────────────────────────────────────────
map_col, legend_col = st.columns([5, 1])

with map_col:
    st.plotly_chart(fig, use_container_width=False, config=dict(
        displayModeBar=True,
        displaylogo=False,
        modeBarButtonsToRemove=["select2d", "lasso2d", "autoScale2d"],
        toImageButtonOptions=dict(format="png", filename=f"lila_{map_choice}"),
    ))

with legend_col:
    st.markdown("")
    st.markdown('<div class="section-tag">Legend</div>', unsafe_allow_html=True)
    for ev, color in EVENT_COLORS.items():
        count = int((df["event"] == ev).sum())
        if count > 0:
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;'
                f'padding:3px 0;border-bottom:1px solid #0f1520;'
                f'font-family:Share Tech Mono,monospace;font-size:0.68rem;">'
                f'<span style="color:{color}">● {ev}</span>'
                f'<span style="color:#4a6a88">{fmt(count)}</span></div>',
                unsafe_allow_html=True,
            )

with st.expander("▸ Raw Event Table", expanded=False):
    cols = [c for c in ["event","user_id","match_id","x","z","pixel_x","pixel_y","ts"] if c in df.columns]
    st.dataframe(df[cols].head(500))

st.markdown("""
<div style="text-align:center;padding:20px 0 8px;font-family:Share Tech Mono,monospace;
font-size:0.58rem;letter-spacing:4px;color:#1e3048;text-transform:uppercase;">
LILA BLACK — MAP INTEL &nbsp;|&nbsp; INTERNAL USE ONLY
</div>""", unsafe_allow_html=True)