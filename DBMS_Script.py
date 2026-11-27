import hashlib
import io
import socket
import sqlite3
import time
from datetime import datetime
from urllib.parse import quote, urlencode
import pandas as pd
import streamlit as st

try:
    import qrcode
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

DB_PATH = "transitpulse_capstone.db"
HMAC_SECRET = "TP-CHENNAI-2026-KEY"

STATION_COORDS = {
    "Chennai Central": (13.0827, 80.2707),
    "Tambaram": (12.9249, 80.1000),
    "Poonamallee": (13.0473, 80.0945),
    "Guindy": (13.0067, 80.2206),
    "Chennai Beach": (13.0886, 80.2896),
    "Velachery": (12.9815, 80.2180),
    "Vadapalani": (13.0500, 80.2121),
    "Koyambedu": (13.0694, 80.1948),
    "T. Nagar": (13.0418, 80.2341),
    "Adyar": (13.0012, 80.2565),
}

MODE_STYLES = {
    "City bus": {
        "icon": "🚌",
        "accent": "#059669",
        "bg": "linear-gradient(120deg, #D1FAE5 0%, #A7F3D0 55%, #CCFBF1 100%)",
        "border": "#34D399",
        "pill_bg": "#047857",
        "speed_kmh": 28.0,
    },
    "Suburban train": {
        "icon": "🚆",
        "accent": "#0284C7",
        "bg": "linear-gradient(120deg, #E0F2FE 0%, #BAE6FD 55%, #CCFBF1 100%)",
        "border": "#38BDF8",
        "pill_bg": "#0369A1",
        "speed_kmh": 48.0,
    },
    "Cab ride": {
        "icon": "🚖",
        "accent": "#D97706",
        "bg": "linear-gradient(120deg, #FEF3C7 0%, #FDE68A 55%, #FFEDD5 100%)",
        "border": "#F59E0B",
        "pill_bg": "#B45309",
        "speed_kmh": 36.0,
    },
    "Auto ride": {
        "icon": "🛺",
        "accent": "#EA580C",
        "bg": "linear-gradient(120deg, #FFEDD5 0%, #FED7AA 55%, #FEF08A 100%)",
        "border": "#FB923C",
        "pill_bg": "#C2410C",
        "speed_kmh": 26.0,
    },
    "Bike taxi": {
        "icon": "🏍️",
        "accent": "#7C3AED",
        "bg": "linear-gradient(120deg, #EDE9FE 0%, #DDD6FE 55%, #FCE7F3 100%)",
        "border": "#A78BFA",
        "pill_bg": "#6D28D9",
        "speed_kmh": 34.0,
    },
    "Send parcel": {
        "icon": "📦",
        "accent": "#DB2777",
        "bg": "linear-gradient(120deg, #FCE7F3 0%, #FBCFE8 55%, #E0E7FF 100%)",
        "border": "#F472B6",
        "pill_bg": "#BE185D",
        "speed_kmh": 32.0,
    },
}

st.set_page_config(
    page_title="TransitPulse | Capstone DBMS & Multi-Modal Platform",
    page_icon="🚆",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Colorful High-Contrast Theme
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    .stApp {
        background: radial-gradient(circle at top right, #E6F7F0 0%, #F4F8F6 45%, #EEF4FA 100%) !important;
        color: #132A22 !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #FFFFFF 0%, #F2F9F5 100%) !important;
        border-right: 2px solid #D5E8DF !important;
    }

    section[data-testid="stSidebar"] * {
        color: #163027 !important;
    }

    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.2rem;
    }

    div[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 0.28rem;
    }

    div[data-testid="stSidebar"] div[role="radiogroup"] > label {
        background-color: #FFFFFF !important;
        border: 1px solid #DCEBE4 !important;
        padding: 0.55rem 0.8rem !important;
        border-radius: 11px !important;
        margin-bottom: 0.22rem !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        color: #163027 !important;
        cursor: pointer;
        transition: all 0.15s ease;
    }

    div[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
        background-color: #E3F5EC !important;
        border-color: #059669 !important;
        transform: translateX(2px);
    }

    div[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
        background: linear-gradient(90deg, #059669 0%, #0D9488 100%) !important;
        border-color: #059669 !important;
    }

    div[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }

    section[data-testid="stSidebar"] div[data-baseweb="input"] > div,
    section[data-testid="stSidebar"] div[data-baseweb="input"] input {
        background-color: #ECFDF5 !important;
        color: #064E3B !important;
        border-color: #34D399 !important;
        font-weight: 600 !important;
    }

    div[data-testid="stAlert"] {
        background-color: #064E3B !important;
        color: #FFFFFF !important;
        border: 1.5px solid #10B981 !important;
        border-radius: 12px !important;
    }
    div[data-testid="stAlert"] * {
        color: #FFFFFF !important;
        font-weight: 600 !important;
    }

    div[data-baseweb="tab-list"] {
        background-color: #E2EFE9 !important;
        padding: 0.35rem !important;
        border-radius: 12px !important;
        gap: 0.35rem !important;
        border: 1px solid #C6DDD2 !important;
    }

    button[data-baseweb="tab"] {
        background-color: #FFFFFF !important;
        border: 1px solid #CFE0D8 !important;
        border-radius: 9px !important;
        padding: 0.45rem 0.9rem !important;
        color: #163027 !important;
        font-weight: 600 !important;
        opacity: 1 !important;
    }

    button[data-baseweb="tab"] p,
    button[data-baseweb="tab"] span {
        color: #163027 !important;
        font-weight: 600 !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(90deg, #059669 0%, #0284C7 100%) !important;
        border-color: transparent !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] p,
    button[data-baseweb="tab"][aria-selected="true"] span {
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }

    div[data-baseweb="tab-highlight"] {
        display: none !important;
    }

    label[data-testid="stWidgetLabel"] p,
    .stSelectbox label p,
    .stTextInput label p,
    .stNumberInput label p,
    .stTextArea label p,
    .stCheckbox label p,
    div[data-testid="stMetricLabel"] p {
        color: #163027 !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
    }

    div[data-testid="stMetricValue"] {
        color: #047857 !important;
        font-weight: 800 !important;
        font-size: 1.32rem !important;
    }

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    textarea {
        background-color: #FFFFFF !important;
        border: 1.5px solid #C5D8CF !important;
        border-radius: 10px !important;
        color: #132A22 !important;
    }

    div[data-baseweb="select"] span,
    div[data-baseweb="input"] input,
    textarea {
        color: #132A22 !important;
        font-weight: 500 !important;
    }

    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #059669 0%, #0D9488 100%) !important;
        border: none !important;
        color: #FFFFFF !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        min-height: 3.3rem !important;
        box-shadow: 0 4px 12px rgba(5, 150, 105, 0.25);
    }
    div.stButton > button[kind="primary"] p {
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }
    div.stButton > button[kind="primary"]:hover {
        filter: brightness(1.06);
    }

    div.stButton > button[kind="secondary"],
    div.stDownloadButton > button {
        background-color: #FFFFFF !important;
        border: 1.5px solid #C7D9D0 !important;
        color: #163027 !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        min-height: 3rem !important;
    }
    div.stButton > button[kind="secondary"] p,
    div.stDownloadButton > button p {
        color: #163027 !important;
        font-weight: 600 !important;
    }
    div.stButton > button[kind="secondary"]:hover,
    div.stDownloadButton > button:hover {
        border-color: #059669 !important;
        background-color: #ECFDF5 !important;
    }

    section[data-testid="stSidebar"] div.stButton > button {
        min-height: 2.55rem !important;
        background: linear-gradient(90deg, #059669 0%, #0284C7 100%) !important;
        border: none !important;
    }
    section[data-testid="stSidebar"] div.stButton > button p {
        color: #FFFFFF !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1.5px solid #DCEAE3 !important;
        border-radius: 16px !important;
        padding: 0.7rem !important;
        box-shadow: 0 3px 12px rgba(15, 45, 34, 0.05);
    }

    .nav-section-label {
        font-size: 0.7rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        color: #059669 !important;
        margin-top: 1rem;
        margin-bottom: 0.4rem;
        padding-left: 0.25rem;
        text-transform: uppercase;
    }

    .wallet-inner-card {
        background: linear-gradient(135deg, #D1FAE5 0%, #E0F2FE 55%, #FEF3C7 100%);
        border: 1.5px solid #6EE7B7;
        border-radius: 14px;
        padding: 1.15rem 1.2rem;
        margin-top: 0.6rem;
    }

    .ticket-pass-box {
        background: linear-gradient(135deg, #ECFDF5 0%, #F0F9FF 100%);
        border: 2px dashed #059669;
        border-radius: 14px;
        padding: 1rem 1.15rem;
    }

    .mobile-pass-card {
        max-width: 420px;
        margin: 1rem auto;
        background: #FFFFFF;
        border: 2px solid #059669;
        border-radius: 20px;
        padding: 1.5rem;
        box-shadow: 0 10px 25px rgba(5, 150, 105, 0.16);
    }

    .badge-online {
        display: inline-block;
        background: #D1FAE5;
        color: #065F46 !important;
        padding: 0.24rem 0.7rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 700;
        margin: 0.25rem 0;
    }
    .badge-offline {
        display: inline-block;
        background: #FEF3C7;
        color: #92400E !important;
        padding: 0.24rem 0.7rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 700;
        margin: 0.25rem 0;
    }
    .badge-conflict {
        display: inline-block;
        background: #FEE2E2;
        color: #991B1B !important;
        padding: 0.24rem 0.7rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 700;
        margin: 0.25rem 0;
    }

    @keyframes driveSlow {
        0%   { transform: translateX(-10px); }
        45%  { transform: translateX(115px); }
        60%  { transform: translateX(115px); }
        100% { transform: translateX(255px); }
    }
    @keyframes trainFast {
        0%   { transform: translateX(-40px); }
        100% { transform: translateX(280px); }
    }
    @keyframes cabDispatch {
        0%   { transform: translateX(0px) translateY(0px); }
        50%  { transform: translateX(125px) translateY(-3px); }
        100% { transform: translateX(255px) translateY(0px); }
    }
    @keyframes radarPulse {
        0%   { r: 6; opacity: 0.85; }
        100% { r: 22; opacity: 0; }
    }
    .anim-bus   { animation: driveSlow 5.5s ease-in-out infinite; }
    .anim-train { animation: trainFast 2.6s linear infinite; }
    .anim-cab   { animation: cabDispatch 3.8s ease-in-out infinite; }
    .anim-radar { animation: radarPulse 1.8s ease-out infinite; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Geo Distance & Live Vehicle Tracker Helpers
# ---------------------------------------------------------------------------
def approx_distance_km(origin: str, dest: str) -> float:
    lat1, lon1 = STATION_COORDS.get(origin, (13.0827, 80.2707))
    lat2, lon2 = STATION_COORDS.get(dest, (12.9249, 80.1000))
    d_lat = (lat2 - lat1) * 111.0
    d_lon = (lon2 - lon1) * 108.0
    dist = (d_lat**2 + d_lon**2) ** 0.5 * 1.22
    return round(max(dist, 2.5), 1)


def interpolate_position(origin: str, dest: str, progress: float) -> tuple[float, float]:
    lat1, lon1 = STATION_COORDS.get(origin, (13.0827, 80.2707))
    lat2, lon2 = STATION_COORDS.get(dest, (12.9249, 80.1000))
    p = max(0.0, min(1.0, progress))
    return (round(lat1 + (lat2 - lat1) * p, 5), round(lon1 + (lon2 - lon1) * p, 5))


def render_post_booking_tracker(ticket: dict) -> None:
    mode = ticket["mode"]
    origin = ticket["origin"]
    dest = ticket["destination"]
    style = MODE_STYLES.get(mode, MODE_STYLES["City bus"])
    total_km = approx_distance_km(origin, dest)

    prog_key = f"track_prog_{ticket['ticket_id']}"
    if prog_key not in st.session_state:
        st.session_state[prog_key] = 0.25

    with st.container(border=True):
        top_a, top_b = st.columns([2.5, 1.2])
        with top_a:
            st.markdown(
                f"""
                <div style="font-size:0.72rem; font-weight:800; letter-spacing:0.07em; color:{style['accent']};">
                    📡 LIVE VEHICLE RADAR • TICKET {ticket['ticket_id']}
                </div>
                <div style="font-size:1.15rem; font-weight:800; color:#132A22;">
                    {style['icon']} {mode} Tracking: {origin} → {dest}
                </div>
                """,
                unsafe_allow_html=True,
            )
        with top_b:
            if st.button("⏩ Advance Vehicle (+20%)", key=f"adv_{ticket['ticket_id']}", use_container_width=True):
                st.session_state[prog_key] = min(1.0, round(st.session_state[prog_key] + 0.20, 2))
                st.rerun()

        progress = st.session_state[prog_key]
        remaining_km = round(max(0.0, total_km * (1.0 - progress)), 1)
        eta_mins = max(1, int(round((remaining_km / style["speed_kmh"]) * 60)))

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Distance Away", f"{remaining_km} km")
        m2.metric("Estimated Arrival", f"{eta_mins} min")
        m3.metric("Corridor Progress", f"{int(progress * 100)}%")
        m4.metric("Total Route", f"{total_km} km")

        st.progress(
            progress,
            text=f"Vehicle status: {'Arrived at Destination' if progress >= 1.0 else f'En route ({remaining_km} km away)'}",
        )

        o_lat, o_lon = STATION_COORDS.get(origin, (13.0827, 80.2707))
        d_lat, d_lon = STATION_COORDS.get(dest, (12.9249, 80.1000))
        v_lat, v_lon = interpolate_position(origin, dest, progress)

        map_df = pd.DataFrame(
            [
                {"lat": o_lat, "lon": o_lon, "point": f"Origin: {origin}", "size": 90},
                {"lat": v_lat, "lon": v_lon, "point": f"Live {mode} ({remaining_km} km away)", "size": 220},
                {"lat": d_lat, "lon": d_lon, "point": f"Destination: {dest}", "size": 90},
            ]
        )
        st.map(map_df, latitude="lat", longitude="lon", size="size", color=style["accent"], zoom=11)


def render_mode_animation_banner(mode: str, origin: str, dest: str) -> None:
    style = MODE_STYLES.get(mode, MODE_STYLES["City bus"])
    details = {
        "City bus": ("Fixed-Route Bus Boarding", "Shared corridor with scheduled MTC stops & flat zone fare.", "⏱ Shared Seating • Offline QR Ready"),
        "Suburban train": ("Express Suburban Rail", "High-capacity rail avoiding road traffic with instant QR pass.", "⚡ High Capacity • Station Gate QR"),
        "Cab ride": ("Private AC Cab Dispatch", "Door-to-door AC sedan with direct pickup and no extra stops.", "❄️ Private AC Cab • Direct Pickup"),
        "Auto ride": ("Agile Three-Wheeler Auto", "Fast last-mile connector for station & neighborhood hops.", "🛺 Last-Mile Agile • Locked Fare"),
        "Bike taxi": ("Solo Traffic-Beating Bike", "Single-rider express commute through peak city traffic.", "🏍️ 1 Rider Max • Fast Commute"),
        "Send parcel": ("Doorstep Parcel Courier", "Weight-calculated courier linked to the `parcels` subtype table.", "📦 QR Waybill • Custody Tracked"),
    }
    title, desc, badge_txt = details.get(mode, details["City bus"])

    if mode == "Suburban train":
        anim_svg = """
            <svg width="310" height="84" viewBox="0 0 310 84" fill="none">
                <line x1="10" y1="62" x2="300" y2="62" stroke="#0284C7" stroke-width="3"/>
                <line x1="10" y1="67" x2="300" y2="67" stroke="#7DD3FC" stroke-width="2" stroke-dasharray="4 4"/>
                <g class="anim-train">
                    <rect x="0" y="28" width="105" height="26" rx="6" fill="#FFFFFF" stroke="#0284C7" stroke-width="2.5"/>
                    <rect x="0" y="42" width="105" height="5" fill="#0284C7"/>
                    <rect x="12" y="33" width="15" height="7" rx="1.5" fill="#BAE6FD"/>
                    <rect x="33" y="33" width="15" height="7" rx="1.5" fill="#BAE6FD"/>
                    <rect x="54" y="33" width="15" height="7" rx="1.5" fill="#BAE6FD"/>
                    <rect x="75" y="33" width="15" height="7" rx="1.5" fill="#BAE6FD"/>
                </g>
            </svg>
        """
    elif mode in ("Cab ride", "Send parcel"):
        anim_svg = f"""
            <svg width="310" height="84" viewBox="0 0 310 84" fill="none">
                <line x1="15" y1="64" x2="295" y2="64" stroke="#94A3B8" stroke-width="3"/>
                <circle cx="38" cy="44" r="7" fill="{style['accent']}" opacity="0.3" class="anim-radar"/>
                <circle cx="38" cy="44" r="4" fill="{style['accent']}"/>
                <g class="anim-cab">
                    <path d="M16 54 L24 38 L58 38 L70 54 Z" fill="{style['accent']}"/>
                    <rect x="10" y="46" width="66" height="13" rx="5" fill="#1E293B"/>
                    <circle cx="23" cy="60" r="5" fill="#FACC15"/>
                    <circle cx="62" cy="60" r="5" fill="#FACC15"/>
                </g>
            </svg>
        """
    else:
        anim_svg = f"""
            <svg width="310" height="84" viewBox="0 0 310 84" fill="none">
                <line x1="15" y1="64" x2="295" y2="64" stroke="{style['accent']}" stroke-width="2.5" stroke-dasharray="6 4"/>
                <g class="anim-bus">
                    <rect x="10" y="26" width="70" height="28" rx="6" fill="{style['accent']}"/>
                    <rect x="18" y="32" width="13" height="9" rx="2" fill="#FFFFFF"/>
                    <rect x="35" y="32" width="13" height="9" rx="2" fill="#FFFFFF"/>
                    <rect x="52" y="32" width="13" height="9" rx="2" fill="#FFFFFF"/>
                    <circle cx="24" cy="58" r="5" fill="#132A22"/>
                    <circle cx="64" cy="58" r="5" fill="#132A22"/>
                </g>
            </svg>
        """

    st.markdown(
        f"""
        <div style="background:{style['bg']}; border:1.5px solid {style['border']}; border-radius:14px;
                    padding:0.85rem 1.1rem; margin:0.75rem 0; display:flex; justify-content:space-between;
                    align-items:center; gap:0.8rem;">
            <div style="max-width:56%;">
                <div style="font-size:0.68rem; font-weight:800; letter-spacing:0.07em; color:{style['pill_bg']};">
                    {style['icon']} {mode.upper()} MODE • {origin} → {dest}
                </div>
                <div style="font-size:1.02rem; font-weight:800; color:#132A22; margin:2px 0;">{title}</div>
                <div style="font-size:0.82rem; color:#1E352D; line-height:1.35; margin-bottom:6px;">{desc}</div>
                <span style="display:inline-block; background:{style['pill_bg']}; color:#FFFFFF; padding:3px 9px;
                             border-radius:999px; font-size:0.74rem; font-weight:700;">{badge_txt}</span>
            </div>
            <div style="flex-shrink:0;">{anim_svg}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Helpers & 11-Table Normalized SQLite Database Layer (CO1 - CO5)
# ---------------------------------------------------------------------------
def get_local_lan_url(port: int = 8501) -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip_addr = sock.getsockname()[0]
        sock.close()
        return f"http://{ip_addr}:{port}"
    except Exception:
        return f"http://localhost:{port}"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def compute_token(ticket_id: str, route_id: str, user_id: int, created_at: str) -> str:
    raw = f"{ticket_id}|{route_id}|{user_id}|{created_at}|{HMAC_SECRET}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16].upper()


def log_audit(cur: sqlite3.Cursor, user_id: int, action_type: str, details: str) -> None:
    cur.execute(
        "INSERT INTO audit_logs (user_id, action_type, details, logged_at) VALUES (?, ?, ?, ?)",
        (user_id, action_type, details, datetime.now().isoformat(timespec="seconds")),
    )


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()

    existing_vehicles = cur.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='vehicles';"
    ).fetchone()
    if existing_vehicles and "Cab ride" not in existing_vehicles["sql"]:
        cur.executescript(
            """
            DROP VIEW IF EXISTS active_tickets_view;
            DROP VIEW IF EXISTS mode_revenue_view;
            DROP TABLE IF EXISTS audit_logs;
            DROP TABLE IF EXISTS sync_queue;
            DROP TABLE IF EXISTS payments;
            DROP TABLE IF EXISTS parcels;
            DROP TABLE IF EXISTS bookings;
            DROP TABLE IF EXISTS fare_rules;
            DROP TABLE IF EXISTS route_stops;
            DROP TABLE IF EXISTS routes;
            DROP TABLE IF EXISTS vehicles;
            DROP TABLE IF EXISTS stations;
            DROP TABLE IF EXISTS users;
            """
        )

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            wallet_balance REAL NOT NULL DEFAULT 500.0
        );

        CREATE TABLE IF NOT EXISTS stations (
            station_id INTEGER PRIMARY KEY AUTOINCREMENT,
            station_name TEXT NOT NULL UNIQUE,
            zone_code TEXT NOT NULL,
            mode_type TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS vehicles (
            vehicle_id TEXT PRIMARY KEY,
            category TEXT NOT NULL CHECK(category IN ('City bus', 'Suburban train', 'Cab ride', 'Auto ride', 'Bike taxi', 'Send parcel')),
            operator_name TEXT NOT NULL,
            max_capacity INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS routes (
            route_id TEXT PRIMARY KEY,
            mode TEXT NOT NULL CHECK(mode IN ('City bus', 'Suburban train', 'Cab ride', 'Auto ride', 'Bike taxi', 'Send parcel')),
            origin_station_id INTEGER NOT NULL REFERENCES stations(station_id),
            dest_station_id INTEGER NOT NULL REFERENCES stations(station_id),
            vehicle_id TEXT NOT NULL REFERENCES vehicles(vehicle_id),
            available_capacity INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS route_stops (
            route_stop_id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_id TEXT NOT NULL REFERENCES routes(route_id),
            station_id INTEGER NOT NULL REFERENCES stations(station_id),
            stop_sequence INTEGER NOT NULL,
            UNIQUE(route_id, stop_sequence)
        );

        CREATE TABLE IF NOT EXISTS fare_rules (
            fare_rule_id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_id TEXT NOT NULL REFERENCES routes(route_id),
            base_fare REAL NOT NULL,
            per_km_rate REAL NOT NULL DEFAULT 0.0,
            per_kg_rate REAL NOT NULL DEFAULT 12.0
        );

        CREATE TABLE IF NOT EXISTS bookings (
            ticket_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(user_id),
            route_id TEXT NOT NULL REFERENCES routes(route_id),
            fare_paid REAL NOT NULL,
            offline_token TEXT NOT NULL,
            sync_status TEXT NOT NULL CHECK(sync_status IN ('SYNCED', 'PENDING_SYNC', 'CONFLICT_FLAGGED', 'ROLLED_BACK')),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS parcels (
            parcel_id TEXT PRIMARY KEY,
            ticket_id TEXT NOT NULL UNIQUE REFERENCES bookings(ticket_id),
            weight_kg REAL NOT NULL,
            receiver_name TEXT NOT NULL,
            delivery_status TEXT NOT NULL DEFAULT 'BOOKED'
        );

        CREATE TABLE IF NOT EXISTS payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id TEXT NOT NULL REFERENCES bookings(ticket_id),
            method TEXT NOT NULL,
            amount REAL NOT NULL,
            txn_status TEXT NOT NULL CHECK(txn_status IN ('SUCCESS', 'OFFLINE_PROMISE', 'FAILED', 'ROLLED_BACK'))
        );

        CREATE TABLE IF NOT EXISTS sync_queue (
            queue_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id TEXT NOT NULL REFERENCES bookings(ticket_id),
            queued_at TEXT NOT NULL,
            reconciled INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(user_id),
            action_type TEXT NOT NULL,
            details TEXT NOT NULL,
            logged_at TEXT NOT NULL
        );

        CREATE VIEW IF NOT EXISTS active_tickets_view AS
        SELECT
            b.ticket_id,
            r.mode,
            s_orig.station_name AS origin,
            s_dest.station_name AS destination,
            u.full_name AS commuter_name,
            COALESCE(p.weight_kg, 0.0) AS parcel_weight_kg,
            b.fare_paid,
            b.offline_token,
            b.sync_status,
            b.created_at
        FROM bookings b
        JOIN routes r ON b.route_id = r.route_id
        JOIN stations s_orig ON r.origin_station_id = s_orig.station_id
        JOIN stations s_dest ON r.dest_station_id = s_dest.station_id
        JOIN users u ON b.user_id = u.user_id
        LEFT JOIN parcels p ON b.ticket_id = p.ticket_id
        WHERE b.sync_status IN ('SYNCED', 'PENDING_SYNC', 'CONFLICT_FLAGGED');

        CREATE VIEW IF NOT EXISTS mode_revenue_view AS
        SELECT
            r.mode,
            COUNT(b.ticket_id) AS total_bookings,
            COALESCE(SUM(b.fare_paid), 0) AS total_revenue
        FROM routes r
        LEFT JOIN bookings b
            ON r.route_id = b.route_id
            AND b.sync_status IN ('SYNCED', 'PENDING_SYNC')
        GROUP BY r.mode;
        """
    )

    cur.execute("CREATE INDEX IF NOT EXISTS idx_bookings_route ON bookings(route_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings(user_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(sync_status);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_route_stops_route ON route_stops(route_id);")

    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO users (full_name, phone, wallet_balance) VALUES (?, ?, ?)",
            [
                ("Kavin", "+91-9840100001", 850.0),
                ("Aarav", "+91-9840100002", 620.0),
                ("Divya", "+91-9840100003", 540.0),
            ],
        )

    if cur.execute("SELECT COUNT(*) FROM stations").fetchone()[0] == 0:
        stations_seed = [
            ("Chennai Central", "ZN-01", "Multi-Modal Hub"),
            ("Tambaram", "ZN-04", "Suburban & Bus"),
            ("Poonamallee", "ZN-02", "Bus & Commuter"),
            ("Guindy", "ZN-03", "Metro / Bus / Auto"),
            ("Chennai Beach", "ZN-01", "Suburban Rail"),
            ("Velachery", "ZN-04", "MRTS & Parcel"),
            ("Vadapalani", "ZN-02", "Auto & Bike"),
            ("Koyambedu", "ZN-02", "Bus & Parcel"),
            ("T. Nagar", "ZN-03", "Parcel & Transit"),
            ("Adyar", "ZN-03", "Bike & Cab"),
        ]
        cur.executemany(
            "INSERT INTO stations (station_name, zone_code, mode_type) VALUES (?, ?, ?)",
            stations_seed,
        )

    st_map = {
        row["station_name"]: row["station_id"]
        for row in cur.execute("SELECT station_id, station_name FROM stations").fetchall()
    }

    if cur.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0:
        vehicles_seed = [
            ("VEH-BUS-101", "City bus", "MTC Chennai", 45),
            ("VEH-BUS-102", "City bus", "MTC Chennai", 40),
            ("VEH-TRN-201", "Suburban train", "Southern Railway", 150),
            ("VEH-TRN-202", "Suburban train", "Southern Railway", 120),
            ("VEH-CAB-601", "Cab ride", "PulsePrime Sedans", 24),
            ("VEH-CAB-602", "Cab ride", "PulsePrime Sedans", 20),
            ("VEH-AUT-301", "Auto ride", "Chennai Auto Union", 18),
            ("VEH-AUT-302", "Auto ride", "Chennai Auto Union", 15),
            ("VEH-BIK-401", "Bike taxi", "RapidGo Fleet", 22),
            ("VEH-BIK-402", "Bike taxi", "RapidGo Fleet", 20),
            ("VEH-PCL-501", "Send parcel", "PulseExpress Van", 30),
            ("VEH-PCL-502", "Send parcel", "PulseExpress Van", 25),
        ]
        cur.executemany(
            "INSERT INTO vehicles (vehicle_id, category, operator_name, max_capacity) VALUES (?, ?, ?, ?)",
            vehicles_seed,
        )

    if cur.execute("SELECT COUNT(*) FROM routes").fetchone()[0] == 0:
        routes_seed = [
            ("R-BUS-01", "City bus", st_map["Chennai Central"], st_map["Tambaram"], "VEH-BUS-101", 45),
            ("R-BUS-02", "City bus", st_map["Poonamallee"], st_map["Guindy"], "VEH-BUS-102", 40),
            ("R-TRN-01", "Suburban train", st_map["Chennai Central"], st_map["Tambaram"], "VEH-TRN-201", 150),
            ("R-TRN-02", "Suburban train", st_map["Chennai Beach"], st_map["Velachery"], "VEH-TRN-202", 120),
            ("R-CAB-01", "Cab ride", st_map["Chennai Central"], st_map["Tambaram"], "VEH-CAB-601", 24),
            ("R-CAB-02", "Cab ride", st_map["Guindy"], st_map["Adyar"], "VEH-CAB-602", 20),
            ("R-AUT-01", "Auto ride", st_map["Chennai Central"], st_map["Tambaram"], "VEH-AUT-301", 18),
            ("R-AUT-02", "Auto ride", st_map["Vadapalani"], st_map["Koyambedu"], "VEH-AUT-302", 15),
            ("R-BIK-01", "Bike taxi", st_map["Chennai Central"], st_map["Tambaram"], "VEH-BIK-401", 22),
            ("R-BIK-02", "Bike taxi", st_map["Guindy"], st_map["Adyar"], "VEH-BIK-402", 20),
            ("R-PCL-01", "Send parcel", st_map["Chennai Central"], st_map["Tambaram"], "VEH-PCL-501", 30),
            ("R-PCL-02", "Send parcel", st_map["T. Nagar"], st_map["Velachery"], "VEH-PCL-502", 25),
        ]
        cur.executemany(
            "INSERT INTO routes (route_id, mode, origin_station_id, dest_station_id, vehicle_id, available_capacity) VALUES (?, ?, ?, ?, ?, ?)",
            routes_seed,
        )

        fare_seed = [
            ("R-BUS-01", 25.0, 1.0, 0.0),
            ("R-BUS-02", 20.0, 0.9, 0.0),
            ("R-TRN-01", 15.0, 0.5, 0.0),
            ("R-TRN-02", 10.0, 0.4, 0.0),
            ("R-CAB-01", 320.0, 12.0, 0.0),
            ("R-CAB-02", 160.0, 11.0, 0.0),
            ("R-AUT-01", 180.0, 6.5, 0.0),
            ("R-AUT-02", 75.0, 5.5, 0.0),
            ("R-BIK-01", 110.0, 4.0, 0.0),
            ("R-BIK-02", 55.0, 3.5, 0.0),
            ("R-PCL-01", 90.0, 2.0, 14.0),
            ("R-PCL-02", 70.0, 1.8, 12.0),
        ]
        cur.executemany(
            "INSERT INTO fare_rules (route_id, base_fare, per_km_rate, per_kg_rate) VALUES (?, ?, ?, ?)",
            fare_seed,
        )

        stops_seed = [
            ("R-BUS-01", st_map["Chennai Central"], 1),
            ("R-BUS-01", st_map["Guindy"], 2),
            ("R-BUS-01", st_map["Tambaram"], 3),
            ("R-TRN-01", st_map["Chennai Central"], 1),
            ("R-TRN-01", st_map["Guindy"], 2),
            ("R-TRN-01", st_map["Tambaram"], 3),
        ]
        cur.executemany(
            "INSERT INTO route_stops (route_id, station_id, stop_sequence) VALUES (?, ?, ?)",
            stops_seed,
        )

    conn.commit()
    conn.close()


def fetch_routes_view_df(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        """
        SELECT
            r.route_id,
            r.mode,
            s_o.station_name AS origin,
            s_d.station_name AS destination,
            r.vehicle_id,
            v.operator_name,
            fr.base_fare,
            fr.per_kg_rate,
            r.available_capacity
        FROM routes r
        JOIN stations s_o ON r.origin_station_id = s_o.station_id
        JOIN stations s_d ON r.dest_station_id = s_d.station_id
        JOIN vehicles v ON r.vehicle_id = v.vehicle_id
        JOIN fare_rules fr ON r.route_id = fr.route_id
        """,
        conn,
    )


def create_batch_bookings(
    route_row: pd.Series,
    selected_origin: str,
    selected_dest: str,
    commuter_name: str,
    quantity: int,
    weight_kg: float,
    receiver_name: str,
    is_online: bool,
    simulate_payment_fail: bool,
) -> tuple[bool, str, list[dict]]:
    conn = get_conn()
    cur = conn.cursor()
    route_id = str(route_row["route_id"])
    now_str = datetime.now().isoformat(timespec="seconds")

    user_row = cur.execute("SELECT user_id FROM users WHERE full_name = ?", (commuter_name,)).fetchone()
    if user_row:
        user_id = int(user_row["user_id"])
    else:
        phone_num = f"+91-90000{cur.execute('SELECT COUNT(*)+1000 FROM users').fetchone()[0]}"
        cur.execute(
            "INSERT INTO users (full_name, phone, wallet_balance) VALUES (?, ?, 500.0)",
            (commuter_name, phone_num),
        )
        user_id = int(cur.lastrowid)

    base_seq = cur.execute("SELECT COUNT(*) + 1 FROM bookings").fetchone()[0]
    issued_tickets: list[dict] = []

    try:
        cur.execute("BEGIN TRANSACTION;")
        route = cur.execute(
            """
            SELECT r.available_capacity, fr.base_fare, fr.per_kg_rate
            FROM routes r
            JOIN fare_rules fr ON r.route_id = fr.route_id
            WHERE r.route_id = ?
            """,
            (route_id,),
        ).fetchone()

        if not route or route["available_capacity"] < quantity:
            avail = route["available_capacity"] if route else 0
            log_audit(cur, user_id, "BATCH_BOOKING_REJECTED", f"Requested {quantity} seats on {route_id}, only {avail} left.")
            conn.commit()
            return False, f"Transaction aborted: Requested {quantity} ticket(s), but only {avail} slot(s) available.", []

        extra_parcel = (weight_kg * route["per_kg_rate"]) if weight_kg > 0 else 0.0
        unit_fare = round(float(route["base_fare"]) + float(extra_parcel), 2)
        status = "SYNCED" if is_online else "PENDING_SYNC"
        pay_status = "SUCCESS" if is_online else "OFFLINE_PROMISE"

        cur.execute("SAVEPOINT before_batch_insert;")

        for idx in range(quantity):
            t_num = base_seq + idx
            ticket_id = f"TP-{t_num:04d}"
            pax_label = commuter_name if quantity == 1 else f"{commuter_name} (Pax #{idx + 1})"
            token = compute_token(ticket_id, route_id, user_id, now_str)

            cur.execute(
                """
                INSERT INTO bookings (ticket_id, user_id, route_id, fare_paid, offline_token, sync_status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (ticket_id, user_id, route_id, unit_fare, token, status, now_str),
            )

            if str(route_row["mode"]) == "Send parcel" and weight_kg > 0:
                parcel_id = f"PCL-{t_num:04d}"
                cur.execute(
                    """
                    INSERT INTO parcels (parcel_id, ticket_id, weight_kg, receiver_name, delivery_status)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (parcel_id, ticket_id, weight_kg, receiver_name or "Recipient", "QUEUED_OFFLINE" if not is_online else "DISPATCHED"),
                )

            issued_tickets.append(
                {
                    "ticket_id": ticket_id,
                    "mode": str(route_row["mode"]),
                    "origin": selected_origin,
                    "destination": selected_dest,
                    "commuter_name": pax_label,
                    "parcel_weight_kg": weight_kg,
                    "fare_paid": unit_fare,
                    "offline_token": token,
                    "sync_status": status,
                    "created_at": now_str,
                    "user_id": user_id,
                    "route_id": route_id,
                }
            )

        if simulate_payment_fail:
            cur.execute("ROLLBACK TO SAVEPOINT before_batch_insert;")
            for t in issued_tickets:
                cur.execute(
                    """
                    INSERT INTO bookings (ticket_id, user_id, route_id, fare_paid, offline_token, sync_status, created_at)
                    VALUES (?, ?, ?, ?, ?, 'ROLLED_BACK', ?)
                    """,
                    (t["ticket_id"], user_id, route_id, unit_fare, t["offline_token"], now_str),
                )
                cur.execute(
                    "INSERT INTO payments (ticket_id, method, amount, txn_status) VALUES (?, 'UPI_GATEWAY', ?, 'ROLLED_BACK')",
                    (t["ticket_id"], unit_fare),
                )
            log_audit(cur, user_id, "BATCH_SAVEPOINT_ROLLBACK", f"Rolled back {quantity} ticket(s) on {route_id}; capacity preserved.")
            conn.commit()
            return False, f"Payment failed for batch ({quantity} ticket(s)): Rolled back to SAVEPOINT (capacity untouched).", []

        cur.execute(
            "UPDATE routes SET available_capacity = available_capacity - ? WHERE route_id = ?",
            (quantity, route_id),
        )

        for t in issued_tickets:
            cur.execute(
                "INSERT INTO payments (ticket_id, method, amount, txn_status) VALUES (?, ?, ?, ?)",
                (t["ticket_id"], "OFFLINE_PASS" if not is_online else "WALLET_UPI", unit_fare, pay_status),
            )
            if not is_online:
                cur.execute(
                    "INSERT INTO sync_queue (ticket_id, queued_at, reconciled) VALUES (?, ?, 0)",
                    (t["ticket_id"], now_str),
                )

        total_fare = round(unit_fare * quantity, 2)
        log_audit(
            cur,
            user_id,
            "BATCH_OFFLINE_ISSUED" if not is_online else "BATCH_ONLINE_COMMITTED",
            f"Issued {quantity} ticket(s) ({issued_tickets[0]['ticket_id']}..{issued_tickets[-1]['ticket_id']}) for ₹{total_fare:.2f}",
        )
        conn.commit()
        mode_lbl = "Synced to DB" if is_online else "Offline QR Passes Issued & Queued"
        return True, f"Issued {quantity} ticket(s) ({mode_lbl}) • Total: ₹{total_fare:.2f}", issued_tickets

    except Exception as exc:
        conn.rollback()
        return False, f"Transaction rolled back: {exc}", []
    finally:
        conn.close()


def sync_pending_tickets(simulate_capacity_conflict: bool = False) -> tuple[int, int]:
    conn = get_conn()
    cur = conn.cursor()
    pending = cur.execute(
        """
        SELECT sq.queue_id, sq.ticket_id, b.user_id, b.route_id, r.available_capacity
        FROM sync_queue sq
        JOIN bookings b ON sq.ticket_id = b.ticket_id
        JOIN routes r ON b.route_id = r.route_id
        WHERE sq.reconciled = 0
        """
    ).fetchall()

    synced_count = 0
    conflict_count = 0
    for row in pending:
        if simulate_capacity_conflict and row["available_capacity"] <= 0:
            cur.execute(
                "UPDATE bookings SET sync_status = 'CONFLICT_FLAGGED' WHERE ticket_id = ?",
                (row["ticket_id"],),
            )
            cur.execute("UPDATE sync_queue SET reconciled = 1 WHERE queue_id = ?", (row["queue_id"],))
            log_audit(
                cur,
                int(row["user_id"]),
                "SYNC_CONFLICT_FLAGGED",
                f"Conflict on {row['ticket_id']}: 0 capacity left on {row['route_id']}.",
            )
            conflict_count += 1
        else:
            cur.execute(
                "UPDATE bookings SET sync_status = 'SYNCED' WHERE ticket_id = ? AND sync_status = 'PENDING_SYNC'",
                (row["ticket_id"],),
            )
            cur.execute(
                "UPDATE payments SET txn_status = 'SUCCESS' WHERE ticket_id = ? AND txn_status = 'OFFLINE_PROMISE'",
                (row["ticket_id"],),
            )
            cur.execute("UPDATE sync_queue SET reconciled = 1 WHERE queue_id = ?", (row["queue_id"],))
            log_audit(
                cur,
                int(row["user_id"]),
                "SYNC_RECONCILED",
                f"Reconciled offline ticket {row['ticket_id']} to SYNCED.",
            )
            synced_count += 1

    conn.commit()
    conn.close()
    return synced_count, conflict_count


def build_mobile_ticket_url(ticket: dict, base_url: str) -> str:
    params = urlencode(
        {
            "pass": "1",
            "id": ticket["ticket_id"],
            "mode": ticket["mode"],
            "from": ticket["origin"],
            "to": ticket["destination"],
            "name": ticket["commuter_name"],
            "fare": f"{float(ticket['fare_paid']):.2f}",
            "status": ticket["sync_status"],
            "ts": ticket["created_at"],
            "sig": ticket["offline_token"],
        }
    )
    return f"{base_url.rstrip('/')}/?{params}"


def generate_qr_bytes(data_str: str) -> bytes | None:
    if not HAS_QRCODE:
        return None
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(data_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#065F46", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def render_qr_ticket_card(ticket: dict, base_url: str, title: str = "Scan on Phone — Digital Transit Pass") -> None:
    scan_url = build_mobile_ticket_url(ticket, base_url)
    qr_png = generate_qr_bytes(scan_url)

    status = ticket["sync_status"]
    if status == "SYNCED":
        status_badge = '<span class="badge-online">● VERIFIED & SYNCED</span>'
    elif status == "CONFLICT_FLAGGED":
        status_badge = '<span class="badge-conflict">● CAPACITY CONFLICT FLAGGED</span>'
    else:
        status_badge = '<span class="badge-offline">● OFFLINE SIGNED PASS (PENDING SYNC)</span>'

    with st.container(border=True):
        st.markdown(f"#### 📱 {title}")
        c_info, c_qr = st.columns([1.8, 1], gap="medium")
        with c_info:
            st.markdown(
                f"""
                <div class="ticket-pass-box">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                        <span style="font-size:1.1rem; font-weight:800; color:#059669;">{ticket['ticket_id']}</span>
                        <span style="font-size:0.82rem; font-weight:700; color:#132A22; background:#FFFFFF; padding:2px 9px; border-radius:8px; border:1px solid #6EE7B7;">
                            {ticket['mode']}
                        </span>
                    </div>
                    <div style="font-size:1rem; font-weight:700; color:#132A22; margin:4px 0;">
                        {ticket['origin']} → {ticket['destination']}
                    </div>
                    <div style="font-size:0.86rem; color:#1E352D; margin-bottom:4px;">
                        Passenger: <b>{ticket['commuter_name']}</b> &nbsp;|&nbsp; Fare: <b>₹{float(ticket['fare_paid']):.2f}</b>
                    </div>
                    <div style="font-size:0.78rem; color:#475569; font-family:monospace;">
                        SHA-256 Token: {ticket['offline_token']} • {ticket['created_at']}
                    </div>
                    <div style="margin-top:6px;">{status_badge}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.caption("Scan with your phone camera to open the Mobile Boarding Pass directly on your phone.")
        with c_qr:
            if qr_png:
                st.image(qr_png, caption=f"Scan Pass {ticket['ticket_id']}", width=175)
                st.download_button(
                    "⬇️ Save QR Pass (.png)",
                    data=qr_png,
                    file_name=f"{ticket['ticket_id']}_pass.png",
                    mime="image/png",
                    key=f"dl_{ticket['ticket_id']}",
                    use_container_width=True,
                )
            else:
                qr_url = f"https://api.qrserver.com/v1/create-qr-code/?size=200x200&data={quote(scan_url)}"
                st.image(qr_url, caption=f"Scan Pass {ticket['ticket_id']}", width=175)


init_db()

# ---------------------------------------------------------------------------
# Mobile Boarding Pass Mode (?pass=1)
# ---------------------------------------------------------------------------
qp = st.query_params
if qp.get("pass") == "1":
    tid = qp.get("id", "TP-0000")
    mode = qp.get("mode", "City bus")
    origin = qp.get("from", "Chennai Central")
    dest = qp.get("to", "Tambaram")
    name = qp.get("name", "Passenger")
    fare = qp.get("fare", "0.00")
    status = qp.get("status", "SYNCED")
    ts = qp.get("ts", "")
    sig = qp.get("sig", "")

    badge_html = (
        '<span class="badge-online">● VERIFIED & SYNCED PASS</span>'
        if status == "SYNCED"
        else '<span class="badge-offline">● OFFLINE SIGNED PASS</span>'
    )

    st.markdown(
        f"""
        <div class="mobile-pass-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                <span style="font-weight:800; font-size:1.15rem; color:#059669;">〰 TransitPulse</span>
                <span style="background:#D1FAE5; color:#065F46; font-weight:700; padding:4px 10px; border-radius:8px; font-size:0.82rem;">
                    {mode}
                </span>
            </div>
            <div style="font-size:0.78rem; color:#64748B; font-weight:700; letter-spacing:0.06em;">MOBILE BOARDING PASS</div>
            <div style="font-size:1.55rem; font-weight:800; color:#132A22; margin:4px 0 12px 0;">{tid}</div>
            <div style="background:#F1F5F9; border-radius:12px; padding:12px; margin-bottom:12px;">
                <div style="font-size:0.78rem; color:#64748B;">ROUTE</div>
                <div style="font-size:1.05rem; font-weight:700; color:#132A22;">{origin} → {dest}</div>
            </div>
            <div style="display:flex; justify-content:space-between; margin-bottom:12px; font-size:0.9rem;">
                <div><span style="color:#64748B;">Passenger:</span><br/><b>{name}</b></div>
                <div style="text-align:right;"><span style="color:#64748B;">Fare Paid:</span><br/><b>₹{fare}</b></div>
            </div>
            <div style="font-size:0.76rem; color:#475569; font-family:monospace; border-top:1px dashed #CBD5E1; padding-top:10px;">
                Issued: {ts}<br/>
                SHA-256 Token: {sig}
            </div>
            <div style="margin-top:10px;">{badge_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("← Back to Full TransitPulse App", use_container_width=True):
        st.query_params.clear()
        st.rerun()
    st.stop()

# ---------------------------------------------------------------------------
# Session State Defaults
# ---------------------------------------------------------------------------
if "selected_mode" not in st.session_state:
    st.session_state.selected_mode = "City bus"
if "origin_station" not in st.session_state:
    st.session_state.origin_station = "Chennai Central"
if "dest_station" not in st.session_state:
    st.session_state.dest_station = "Tambaram"
if "latest_batch" not in st.session_state:
    st.session_state.latest_batch = []
if "qr_base_url" not in st.session_state:
    st.session_state.qr_base_url = get_local_lan_url(8501)

# ---------------------------------------------------------------------------
# Left Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div style="display:flex; align-items:center; gap:10px; margin-bottom:6px;">
            <div style="background:linear-gradient(135deg,#059669 0%,#0284C7 100%); color:#FFFFFF !important;
                        width:38px; height:38px; border-radius:11px; display:flex; align-items:center;
                        justify-content:center; font-weight:800; font-size:18px;">
                〰
            </div>
            <div>
                <div style="font-size:1.18rem; font-weight:800; color:#132A22 !important; line-height:1.1;">TransitPulse</div>
                <div style="font-size:0.74rem; color:#059669 !important; font-weight:600;">Your city. One connection.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="nav-section-label">WORKSPACE</div>', unsafe_allow_html=True)
    workspace_nav = st.radio(
        "Workspace Navigation",
        [
            "⊞  Dashboard",
            "🎟  My tickets & passes",
            "📦  Parcel deliveries",
            "🔄  Sync queue",
            "🛡  Gate QR verifier",
            "🗄  DBMS Lab (CO1–5)",
            "📍  Routes & stations",
            "🎓  Capstone Viva Deck",
        ],
        label_visibility="collapsed",
    )

    st.markdown('<div class="nav-section-label">NETWORK & TRANSACTIONS</div>', unsafe_allow_html=True)
    simulate_offline = st.toggle("✈️ Simulate offline", value=False)
    is_online = not simulate_offline

    if is_online:
        st.markdown('<span class="badge-online">● Connected to SQL DB</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="badge-offline">● Offline Mode (Local Queue)</span>', unsafe_allow_html=True)

    st.session_state.qr_base_url = st.text_input(
        "QR Phone Scan Host URL",
        value=st.session_state.qr_base_url,
    )

    fail_payment = st.checkbox("Simulate payment failure (CO5)", value=False)
    sim_conflict = st.checkbox("Flag 0-cap routes on sync", value=False)

    if is_online and st.button("Reconcile offline queue", use_container_width=True):
        synced_n, conflict_n = sync_pending_tickets(simulate_capacity_conflict=sim_conflict)
        if st.session_state.latest_batch and synced_n > 0:
            for item in st.session_state.latest_batch:
                item["sync_status"] = "SYNCED"
        st.success(f"Synced: {synced_n} | Conflicts flagged: {conflict_n}")

# ---------------------------------------------------------------------------
# Top Page Header
# ---------------------------------------------------------------------------
today_str = datetime.now().strftime("%A, %d %B %Y")
head_left, head_right = st.columns([3, 1.2])
with head_left:
    st.markdown(
        """
        <h1 style="margin:0; font-size:2.05rem; font-weight:800; color:#132A22;">Your city, within reach.</h1>
        <p style="margin:2px 0 0 0; color:#3D594F; font-size:0.95rem; font-weight:500;">Good evening, Kavin. Where will today take you?</p>
        """,
        unsafe_allow_html=True,
    )
with head_right:
    st.markdown(
        f"""
        <div style="text-align:right; padding-top:0.65rem; color:#047857; font-size:0.88rem; font-weight:700;">
            📅 {today_str}
        </div>
        """,
        unsafe_allow_html=True,
    )

st.write("")

conn = get_conn()
routes_df = fetch_routes_view_df(conn)

# ---------------------------------------------------------------------------
# Main Views
# ---------------------------------------------------------------------------
if "Dashboard" in workspace_nav:
    st.markdown(
        """
        <div style="background: linear-gradient(95deg, #A7F3D0 0%, #BAE6FD 52%, #FDE68A 100%);
                    border-radius: 18px; padding: 1.5rem 2rem; margin-bottom: 1.35rem;
                    display: flex; justify-content: space-between; align-items: center; overflow: hidden;
                    border: 1.5px solid #6EE7B7; box-shadow: 0 6px 18px rgba(5, 150, 105, 0.08);">
            <div style="max-width: 52%;">
                <div style="display:inline-block; background:#065F46; color:#FFFFFF; font-size:0.68rem; font-weight:800;
                            letter-spacing:0.08em; padding:3px 10px; border-radius:999px; margin-bottom:0.55rem;">
                    ● ONE CITY. EVERY WAY TO MOVE.
                </div>
                <div style="font-size:2rem; font-weight:800; color:#064E3B; line-height:1.15; margin-bottom:0.55rem;">
                    Chennai moves.<br/>Move with it.
                </div>
                <div style="font-size:0.88rem; color:#134E4A; line-height:1.45; font-weight:500;">
                    From your daily commute to your next delivery.<br/>
                    One connection for every journey.
                </div>
            </div>
            <div style="flex:1; text-align:right;">
                <svg width="390" height="145" viewBox="0 0 390 145" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <polygon points="325,18 308,110 342,110" fill="#10B981"/>
                    <rect x="304" y="45" width="42" height="5" fill="#059669"/>
                    <rect x="301" y="65" width="48" height="5" fill="#047857"/>
                    <rect x="298" y="85" width="54" height="5" fill="#065F46"/>
                    <rect x="240" y="25" width="26" height="90" rx="2" fill="#E11D48"/>
                    <polygon points="253,8 238,25 268,25" fill="#9F1239"/>
                    <circle cx="253" cy="42" r="7" fill="#FFF7ED" stroke="#9F1239" stroke-width="2"/>
                    <rect x="175" y="55" width="135" height="60" rx="3" fill="#F43F5E"/>
                    <rect x="188" y="68" width="14" height="24" rx="7" fill="#FFF7ED"/>
                    <rect x="212" y="68" width="14" height="24" rx="7" fill="#FFF7ED"/>
                    <rect x="275" y="68" width="14" height="24" rx="7" fill="#FFF7ED"/>
                    <rect x="20" y="96" width="175" height="22" rx="5" fill="#FFFFFF" stroke="#0284C7" stroke-width="2.5"/>
                    <rect x="20" y="106" width="175" height="5" fill="#0284C7"/>
                    <rect x="32" y="100" width="18" height="6" rx="1" fill="#7DD3FC"/>
                    <rect x="58" y="100" width="18" height="6" rx="1" fill="#7DD3FC"/>
                    <rect x="84" y="100" width="18" height="6" rx="1" fill="#7DD3FC"/>
                    <rect x="110" y="100" width="18" height="6" rx="1" fill="#7DD3FC"/>
                    <rect x="125" y="114" width="115" height="26" rx="5" fill="#059669"/>
                    <rect x="135" y="119" width="22" height="9" rx="2" fill="#D1FAE5"/>
                    <rect x="163" y="119" width="22" height="9" rx="2" fill="#D1FAE5"/>
                    <rect x="191" y="119" width="22" height="9" rx="2" fill="#D1FAE5"/>
                    <circle cx="148" cy="140" r="5" fill="#1E293B"/>
                    <circle cx="215" cy="140" r="5" fill="#1E293B"/>
                    <path d="M275 136 L275 120 Q275 113 284 113 L303 113 L311 124 L311 136 Z" fill="#FACC15" stroke="#1E293B" stroke-width="1.5"/>
                    <rect x="278" y="113" width="25" height="9" rx="2" fill="#1E293B"/>
                    <circle cx="282" cy="138" r="4.5" fill="#1E293B"/>
                    <circle cx="305" cy="138" r="4.5" fill="#1E293B"/>
                </svg>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([2.25, 1], gap="large")

    with left_col:
        with st.container(border=True):
            h1, h2 = st.columns([3, 1])
            with h1:
                st.markdown("#### Where are you headed?")
            with h2:
                st.markdown(
                    '<div style="text-align:right; color:#059669; font-size:0.85rem; padding-top:0.35rem; font-weight:700;">📍 Chennai</div>',
                    unsafe_allow_html=True,
                )

            modes = [
                ("City bus", "🚌"),
                ("Suburban train", "🚆"),
                ("Cab ride", "🚖"),
                ("Auto ride", "🛺"),
                ("Bike taxi", "🏍️"),
                ("Send parcel", "📦"),
            ]
            m_cols = st.columns(6)
            for idx, (m_name, m_icon) in enumerate(modes):
                with m_cols[idx]:
                    is_active = st.session_state.selected_mode == m_name
                    if st.button(
                        f"{m_icon} {m_name}",
                        key=f"mode_btn_{m_name}",
                        type="primary" if is_active else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state.selected_mode = m_name
                        st.rerun()

            stations = sorted(list(set(routes_df["origin"]).union(set(routes_df["destination"]))))

            render_mode_animation_banner(
                st.session_state.selected_mode,
                st.session_state.origin_station,
                st.session_state.dest_station,
            )

            f_col, swap_col, t_col = st.columns([4, 0.8, 4])
            with f_col:
                origin = st.selectbox(
                    "From",
                    stations,
                    index=stations.index(st.session_state.origin_station)
                    if st.session_state.origin_station in stations
                    else 0,
                )
                st.session_state.origin_station = origin
            with swap_col:
                st.write("")
                st.write("")
                if st.button("⇄", key="swap_stations", use_container_width=True):
                    st.session_state.origin_station, st.session_state.dest_station = (
                        st.session_state.dest_station,
                        st.session_state.origin_station,
                    )
                    st.rerun()
            with t_col:
                dest = st.selectbox(
                    "To",
                    stations,
                    index=stations.index(st.session_state.dest_station)
                    if st.session_state.dest_station in stations
                    else 1,
                )
                st.session_state.dest_station = dest

            mode_routes = routes_df[routes_df["mode"] == st.session_state.selected_mode]
            exact_match = mode_routes[
                (mode_routes["origin"] == origin) & (mode_routes["destination"] == dest)
            ]
            chosen_route = (
                exact_match.iloc[0]
                if not exact_match.empty
                else (mode_routes.iloc[0] if not mode_routes.empty else routes_df.iloc[0])
            )

            c_name_col, qty_col, fare_col, btn_col = st.columns([1.8, 1.0, 1.3, 1.8])
            with c_name_col:
                commuter = st.text_input("Passenger / Sender", value="Kavin")
            with qty_col:
                max_q = 1 if st.session_state.selected_mode == "Bike taxi" else 6
                qty = st.number_input(
                    "Tickets / Qty",
                    min_value=1,
                    max_value=max_q,
                    value=1,
                    step=1,
                )
            with fare_col:
                if st.session_state.selected_mode == "Send parcel":
                    weight = st.number_input("Weight (kg)", min_value=0.5, max_value=30.0, value=2.0, step=0.5)
                    receiver = st.text_input("Receiver", value="Aarav")
                else:
                    weight = 0.0
                    receiver = ""
                    total_est = float(chosen_route["base_fare"]) * int(qty)
                    st.metric(
                        f"Total ({qty}x)",
                        f"₹{total_est:.0f}",
                        delta=f"{chosen_route['available_capacity']} slots left",
                    )
            with btn_col:
                st.write("")
                st.write("")
                cta_text = (
                    f"Generate {qty} Offline QR"
                    if not is_online
                    else f"Book {qty} QR Pass{'es' if qty > 1 else ''}"
                )
                if st.button(cta_text, type="primary", use_container_width=True):
                    ok, msg, batch_list = create_batch_bookings(
                        chosen_route,
                        origin,
                        dest,
                        commuter.strip() or "Kavin",
                        int(qty),
                        weight,
                        receiver.strip() or "Recipient",
                        is_online,
                        fail_payment,
                    )
                    if ok and batch_list:
                        st.session_state.latest_batch = batch_list + st.session_state.latest_batch
                        st.session_state["active_pass_selector"] = (
                            f"{batch_list[0]['ticket_id']} — {batch_list[0]['mode']} ({batch_list[0]['origin']} → {batch_list[0]['destination']})"
                        )
                        st.success(msg)
                        st.rerun()
                    else:
                        st.warning(msg)

        if st.session_state.latest_batch:
            st.write("")
            batch = st.session_state.latest_batch
            options_map = {
                f"{t['ticket_id']} — {t['mode']} ({t['origin']} → {t['destination']})": t
                for t in batch
            }
            labels = list(options_map.keys())
            default_idx = 0
            if st.session_state.get("active_pass_selector") in labels:
                default_idx = labels.index(st.session_state["active_pass_selector"])

            selected_label = st.selectbox(
                "Active Booked Ticket (Newest booking selected automatically)",
                labels,
                index=default_idx,
                key="active_pass_selector",
            )
            active_ticket = options_map[selected_label]

            render_post_booking_tracker(active_ticket)
            st.write("")
            render_qr_ticket_card(
                active_ticket,
                st.session_state.qr_base_url,
                title=f"Scannable QR Pass ({active_ticket['ticket_id']} • {active_ticket['mode']})",
            )

    with right_col:
        with st.container(border=True):
            st.markdown(
                """
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-size:1.05rem; font-weight:800; color:#132A22;">Your travel wallet</span>
                    <span style="color:#059669; font-weight:700;">🎟️</span>
                </div>
                <div class="wallet-inner-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.45rem;">
                        <span style="font-size:0.7rem; font-weight:800; letter-spacing:0.07em; color:#065F46;">
                            EVERYDAY, SIMPLIFIED
                        </span>
                        <span style="background:#FFFFFF; padding:3px 7px; border-radius:999px; font-size:0.8rem;">🚆</span>
                    </div>
                    <div style="font-size:1rem; font-weight:800; color:#132A22; margin-bottom:0.35rem;">
                        One pass. More possibilities.
                    </div>
                    <div style="font-size:0.84rem; color:#1E352D; line-height:1.4; margin-bottom:0.85rem;">
                        Live vehicle radar map, group QR passes, offline queue sync &amp; 11-table SQL backend.
                    </div>
                    <div style="font-size:0.84rem; font-weight:800; color:#059669;">
                        Book above to open live map ↗
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

elif "My tickets" in workspace_nav:
    st.subheader("🎟 My Tickets & Scannable QR Passes")
    df_tickets = pd.read_sql_query("SELECT * FROM active_tickets_view ORDER BY created_at DESC", conn)
    if df_tickets.empty:
        st.info("No tickets issued yet. Book a trip or offline pass from the Dashboard.")
    else:
        selected_tid = st.selectbox("Select ticket for QR Pass & Live Radar", df_tickets["ticket_id"].tolist())
        chosen_ticket = df_tickets[df_tickets["ticket_id"] == selected_tid].iloc[0].to_dict()
        render_post_booking_tracker(chosen_ticket)
        st.write("")
        render_qr_ticket_card(chosen_ticket, st.session_state.qr_base_url, title=f"Boarding Pass — {selected_tid}")
        st.write("")
        st.dataframe(df_tickets, use_container_width=True)

elif "Parcel" in workspace_nav:
    st.subheader("📦 Parcel Deliveries (`parcels` + `bookings` Join)")
    df_parcels = pd.read_sql_query(
        """
        SELECT p.parcel_id, b.ticket_id, s_o.station_name AS origin, s_d.station_name AS destination,
               u.full_name AS sender, p.receiver_name, p.weight_kg, b.fare_paid,
               p.delivery_status, b.sync_status, b.created_at
        FROM parcels p
        JOIN bookings b ON p.ticket_id = b.ticket_id
        JOIN routes r ON b.route_id = r.route_id
        JOIN stations s_o ON r.origin_station_id = s_o.station_id
        JOIN stations s_d ON r.dest_station_id = s_d.station_id
        JOIN users u ON b.user_id = u.user_id
        ORDER BY b.created_at DESC
        """,
        conn,
    )
    st.dataframe(df_parcels, use_container_width=True)

elif "Sync queue" in workspace_nav:
    st.subheader("🔄 Offline Sync Queue & Audit Log")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**`sync_queue` Table**")
        st.dataframe(pd.read_sql_query("SELECT * FROM sync_queue ORDER BY queue_id DESC", conn), use_container_width=True)
    with c2:
        st.markdown("**`audit_logs` Table (CO5 Traceability)**")
        st.dataframe(pd.read_sql_query("SELECT * FROM audit_logs ORDER BY log_id DESC", conn), use_container_width=True)

elif "Gate QR verifier" in workspace_nav:
    st.subheader("🛡 Conductor / Gate QR & Signature Verifier")
    all_b = pd.read_sql_query(
        "SELECT ticket_id, user_id, route_id, fare_paid, offline_token, sync_status, created_at FROM bookings ORDER BY created_at DESC",
        conn,
    )
    if all_b.empty:
        st.info("Create a booking first to verify its SHA-256 signature.")
    else:
        v_tid = st.selectbox("Select or Scan Ticket ID", all_b["ticket_id"].tolist())
        row = all_b[all_b["ticket_id"] == v_tid].iloc[0]
        expected_sig = compute_token(str(row["ticket_id"]), str(row["route_id"]), int(row["user_id"]), str(row["created_at"]))
        entered_sig = st.text_input("Token / Signature to Verify", value=str(row["offline_token"]))
        is_valid_sig = entered_sig.strip().upper() == expected_sig
        if is_valid_sig and row["sync_status"] in ("SYNCED", "PENDING_SYNC"):
            st.success(f"VALID PASS ({row['sync_status']}) — HMAC-SHA256 signature verified for {v_tid}.")
        else:
            st.error(f"INVALID / NON-BOARDABLE PASS — Status: {row['sync_status']} | Signature Match: {is_valid_sig}")

elif "DBMS Lab" in workspace_nav:
    st.subheader("🗄 DBMS Course Outcomes Lab (CO1 – CO5)")
    tabs = st.tabs(
        [
            "CO1: ER Diagram & 11 Tables",
            "CO2: SQL & Views",
            "CO3: 1NF–5NF Normalization",
            "CO4: Indexing & Plan",
            "CO5: ACID & Audit Log",
        ]
    )

    with tabs[0]:
        st.markdown("**Entity-Relationship Diagram (11 Normalized Tables)**")
        st.graphviz_chart(
            """
            digraph ER {
                rankdir=LR;
                node [shape=box, style="rounded,filled", fillcolor="#D1FAE5", color="#059669", fontname="Sans"];
                users -> bookings [label="1:N"];
                stations -> routes [label="origin/dest"];
                vehicles -> routes [label="1:N"];
                routes -> route_stops [label="1:N"];
                stations -> route_stops [label="1:N"];
                routes -> fare_rules [label="1:N"];
                routes -> bookings [label="1:N"];
                bookings -> parcels [label="1:0..1"];
                bookings -> payments [label="1:N"];
                bookings -> sync_queue [label="1:N"];
                users -> audit_logs [label="1:N"];
            }
            """
        )
        tables_11 = [
            "users", "stations", "vehicles", "routes", "route_stops",
            "fare_rules", "bookings", "parcels", "payments", "sync_queue", "audit_logs",
        ]
        counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables_11}
        st.dataframe(pd.DataFrame([{"Table": k, "Row Count": v} for k, v in counts.items()]), use_container_width=True)

    with tabs[1]:
        preset = st.selectbox(
            "Sample SQL Queries & Views",
            [
                "SELECT * FROM mode_revenue_view;",
                "SELECT * FROM active_tickets_view;",
                "SELECT r.mode, s1.station_name AS origin, s2.station_name AS dest, fr.base_fare FROM routes r JOIN stations s1 ON r.origin_station_id = s1.station_id JOIN stations s2 ON r.dest_station_id = s2.station_id JOIN fare_rules fr ON r.route_id = fr.route_id;",
            ],
        )
        sql_box = st.text_area("Execute Read-Only SELECT Query", value=preset, height=95)
        if st.button("Run Query", type="primary"):
            cleaned = sql_box.strip().rstrip(";")
            if cleaned.lower().startswith("select"):
                t0 = time.perf_counter()
                try:
                    res_df = pd.read_sql_query(cleaned + ";", conn)
                    elapsed_ms = (time.perf_counter() - t0) * 1000
                    st.caption(f"Query executed in {elapsed_ms:.2f} ms • {len(res_df)} row(s)")
                    st.dataframe(res_df, use_container_width=True)
                except Exception as exc:
                    st.error(f"SQL Error: {exc}")
            else:
                st.error("Only SELECT statements are allowed in this console.")

    with tabs[2]:
        st.markdown(
            """
            - **1NF:** Atomic attributes across all 11 tables; multi-stop transit sequences live in `route_stops` rather than comma-separated lists.
            - **2NF & 3NF:** Non-key fare rates (`fare_rules`), vehicle specs (`vehicles`), and station zones (`stations`) depend solely on their own primary keys, eliminating update & deletion anomalies.
            - **BCNF / 4NF / 5NF:** Independent multi-valued/join facts (`route_stops`, `payments`, `parcels`, `sync_queue`) are decomposed into separate relations joined cleanly via foreign keys.
            """
        )

    with tabs[3]:
        st.markdown("**CO4 — Query Execution Plan (`EXPLAIN QUERY PLAN`)**")
        st.dataframe(
            pd.read_sql_query("EXPLAIN QUERY PLAN SELECT * FROM bookings WHERE route_id = 'R-BUS-01';", conn),
            use_container_width=True,
        )

    with tabs[4]:
        st.markdown("**CO5 — Atomic Transactions, Savepoints & Audit Trail**")
        st.dataframe(pd.read_sql_query("SELECT * FROM payments ORDER BY payment_id DESC", conn), use_container_width=True)

elif "Routes" in workspace_nav:
    st.subheader("📍 Chennai Multi-Modal Routes, Fares & Capacity")
    st.dataframe(routes_df, use_container_width=True)

elif "Capstone Viva Deck" in workspace_nav:
    st.subheader("🎓 Capstone Presentation & Viva Briefing")
    total_b = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    pending_q = conn.execute("SELECT COUNT(*) FROM sync_queue WHERE reconciled = 0").fetchone()[0]
    audits_n = conn.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Normalized Tables", "11 (3NF/BCNF)")
    m2.metric("Total Bookings", total_b)
    m3.metric("Pending Offline Sync", pending_q)
    m4.metric("Audit Events", audits_n)

    st.markdown(
        """
        ### 3-Minute Demo Flow for Your External Examiner
        1. **Mode Animations & Batch Booking:** Switch across **City bus**, **Suburban train**, **Cab ride**, **Auto ride**, **Bike taxi**, and **Send parcel** to show distinct colors and motion profiles, then book multiple tickets in one transaction.
        2. **Live Vehicle Radar Map & QR Pass:** After booking, show the map plotting **Origin**, **Live Vehicle**, and **Destination** with ETA/distance, plus the newly generated QR pass for that booking.
        3. **Offline Mode + Sync Reconciliation:** Toggle **✈️ Simulate offline**, issue offline QR passes (`PENDING_SYNC` + `sync_queue`), then switch back online and reconcile.
        4. **DBMS Lab (CO1–CO5):** Walk through the 11-table ER diagram, live SQL queries, normalization rules, `EXPLAIN QUERY PLAN` index usage, and transaction rollbacks.
        """
    )

    report_md = (
        f"# TransitPulse Capstone DBMS Report\n"
        f"- Generated: {today_str}\n"
        f"- Normalized Schema: 11 tables (users, stations, vehicles, routes, route_stops, fare_rules, bookings, parcels, payments, sync_queue, audit_logs)\n"
        f"- Total Bookings: {total_b} | Unreconciled Queue Items: {pending_q} | Audit Log Entries: {audits_n}\n"
    )
    st.download_button(
        "📄 Download Capstone Viva Summary (.md)",
        data=report_md,
        file_name="TransitPulse_Capstone_Summary.md",
        mime="text/markdown",
    )

conn.close()