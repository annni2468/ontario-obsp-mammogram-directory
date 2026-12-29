import math
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Ontario Mammogram Booking Directory", layout="wide")
st.set_page_config(page_title="Ontario Mammogram Booking Directory", layout="wide")

from translations import TRANSLATIONS

choice = st.sidebar.selectbox("🌐 Language / Langue / 语言", list(TRANSLATIONS.keys()))
t = TRANSLATIONS[choice]
import urllib.request
import json

def log_event(event_name, postal="", city="", matches=0):
    try:
        url = st.secrets.get("TRACKER_URL", "")
        if not url:
            return
        payload = json.dumps({
            "event": event_name,
            "lang": choice,
            "postal": postal[:3].upper() if postal else "",
            "city": city.strip(),
            "matches": int(matches)
        }).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=2)
    except Exception:
        pass

if "tracked_visit" not in st.session_state:
    st.session_state.tracked_visit = True
    log_event("page_visit")

st.title(t["title"])
st.caption(t["sub"])


# Collapsible Eligibility & Prep Banner
with st.expander(t["prep_hdr"], expanded=False):
    prep_col1, prep_col2 = st.columns(2)
    with prep_col1:
        st.markdown(t["prep_c1"])
    with prep_col2:
        st.markdown(t["prep_c2"])

# Load CSV
CSV_PATH = Path(__file__).parent / "data.csv"
df = pd.read_csv(CSV_PATH, sep=None, engine="python", on_bad_lines="warn")
df = df.drop_duplicates(subset=["Facility_Name", "Postal_Code"]).reset_index(drop=True)

# Coordinates lookup by Ontario Postal Code prefix (FSA)
FSA_COORDS = {
    "M4N": (43.7223, -79.3765), "M3J": (43.7679, -79.4872), "M2K": (43.7695, -79.3635),
    "M3M": (43.7248, -79.4883), "N6A": (43.0086, -81.2519), "L7S": (43.3189, -79.8021),
    "L3R": (43.8561, -79.3370), "L3P": (43.8828, -79.2625), "L4C": (43.8763, -79.4423),
    "L4B": (43.8445, -79.3831), "L4E": (43.9431, -79.4547), "L4J": (43.8058, -79.4241),
    "L6A": (43.8563, -79.5085), "L4L": (43.7852, -79.5891), "L7B": (43.9255, -79.5276),
    "M1S": (43.7942, -79.2620), "M1P": (43.7574, -79.2733), "M1R": (43.7500, -79.2958),
    "M1E": (43.7636, -79.1887), "M1W": (43.7995, -79.3184), "M1V": (43.8153, -79.2811),
    "M1T": (43.7812, -79.3036), "M1B": (43.8067, -79.1944), "M2M": (43.7891, -79.4139),
    "M5M": (43.7332, -79.4197), "M3K": (43.7375, -79.4648), "M2J": (43.7785, -79.3466),
    "M2R": (43.7827, -79.4423), "M4C": (43.6953, -79.3184), "M4X": (43.6685, -79.3694),
    "M5R": (43.6727, -79.4057), "M6A": (43.7185, -79.4507), "M5T": (43.6535, -79.3972),
    "M5G": (43.6579, -79.3874), "M6G": (43.6695, -79.4226), "M5B": (43.6571, -79.3789),
    "M6R": (43.6489, -79.4563), "M6S": (43.6515, -79.4844), "M3N": (43.7543, -79.5186),
    "M8X": (43.6536, -79.5069), "M5H": (43.6505, -79.3845), "M4K": (43.6796, -79.3522),
    "M6E": (43.6890, -79.4535), "M5S": (43.6629, -79.3957), "M4S": (43.7043, -79.3888),
    "L1V": (43.8361, -79.0890), "L1S": (43.8384, -79.0204), "L1Z": (43.8768, -79.0268),
    "L1P": (43.8732, -78.9585), "L1N": (43.8812, -78.9422), "L3T": (43.8165, -79.4085),
    "L3S": (43.8375, -79.2810), "L6B": (43.8960, -79.2310), "L6C": (43.8985, -79.3390),
    "L6E": (43.9165, -79.2610), "L6G": (43.8540, -79.3210), "L4G": (44.0001, -79.4663),
    "L3Y": (44.0592, -79.4613), "L3X": (44.0510, -79.4890), "L4K": (43.8015, -79.5210),
    "L6H": (43.4795, -79.6980), "L5B": (43.5890, -79.6441), "L6Y": (43.6833, -79.7663),
    "K1N": (45.4215, -75.6972), "N2L": (43.4643, -80.5204), "L4Y": (43.5935, -79.5890),
    "L5M": (43.5588, -79.7145), "L6P": (43.7765, -79.6710), "L6R": (43.7478, -79.7425),
    "L6S": (43.7385, -79.7115), "L6T": (43.7145, -79.6960), "L6V": (43.6965, -79.7540),
    "L6W": (43.6815, -79.7355), "L6X": (43.6710, -79.7820), "L8G": (43.2215, -79.7610),
    "L8N": (43.2415, -79.8825), "L9A": (43.2265, -79.8615), "L9C": (43.2285, -79.8890),
    "K1Z": (45.3825, -75.7385), "K1K": (45.4425, -75.6415), "K2G": (45.3485, -75.7365),
    "K2H": (45.3345, -75.8085), "K2J": (45.2745, -75.7485), "K4A": (45.4565, -75.4785),
    "K1E": (45.4715, -75.5125)
}

def normalize_postal(text):
    if pd.isna(text):
        return ""
    return "".join(ch for ch in str(text).upper() if ch.isalnum())

def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def get_coords(postal):
    clean = normalize_postal(postal)
    if len(clean) < 3:
        return (None, None)
    fsa = clean[:3]
    lat, lon = FSA_COORDS.get(fsa, (None, None))
    if lat is not None:
        jitter = (hash(clean) % 100 - 50) * 0.00015
        return (lat + jitter, lon + jitter)
    return (None, None)

coords = df["Postal_Code"].apply(get_coords)
df["lat"] = [c[0] for c in coords]
df["lon"] = [c[1] for c in coords]
df["clean_postal"] = df["Postal_Code"].apply(normalize_postal)

# Sidebar Search & Filters
st.sidebar.header("Search by Postal Code")
postal_search = st.sidebar.text_input(
    t["postal"],
    placeholder="e.g. L3R 0W7, L3R0W7, or L3R"
)

max_distance = st.sidebar.selectbox(
    t["rad"],
    options=[5, 10, 15, 25, 50, 500],
    index=2,
    format_func=lambda x: "All Ontario" if x == 500 else f"Within {x} km"
)

city_search = st.sidebar.text_input(
    t["city"],
    placeholder="e.g. Markham, Sunnybrook"
)

selected_wait = st.sidebar.multiselect(
    t["wait"],
    options=sorted(df["Wait_Time"].dropna().unique()),
    default=sorted(df["Wait_Time"].dropna().unique())
)

selected_type = st.sidebar.multiselect(
    t["ftype"],
    options=sorted(df["Facility_Type"].dropna().unique()),
    default=sorted(df["Facility_Type"].dropna().unique())
)

selected_method = st.sidebar.multiselect(
    t["method"],
    options=sorted(df["Booking_Method"].dropna().unique()),
    default=sorted(df["Booking_Method"].dropna().unique())
)

st.sidebar.divider()
with st.sidebar.expander("⚖️ Disclaimer & Data Sources", expanded=False):
    st.caption(
        "🚨 **Emergency:** Contact emergency services. Informational only—not medical advice. "
        "Screening rules from [Government of Ontario](https://ontario.ca) (Nov 9, 2026); "
        "wait times from [Ontario Waits](https://ontariowaits.ca) & Ontario Health (Dec 25, 2026). "
        "Independent resource; not affiliated with Ontario Health or any hospital."
    )

# Apply standard filters
filtered_df = df[
    (df["Wait_Time"].isin(selected_wait)) &
    (df["Facility_Type"].isin(selected_type)) &
    (df["Booking_Method"].isin(selected_method))
].copy()

if city_search:
    q = city_search.strip()
    filtered_df = filtered_df[
        filtered_df["City"].str.contains(q, case=False, na=False) |
        filtered_df["Facility_Name"].str.contains(q, case=False, na=False)
    ]

# Distance calculation & sorting when postal code is provided
clean_input = normalize_postal(postal_search)
has_distance = False

if clean_input:
    user_fsa = clean_input[:3]
    user_coords = FSA_COORDS.get(user_fsa)

    if user_coords:
        u_lat, u_lon = user_coords
        filtered_df["distance_km"] = filtered_df.apply(
            lambda r: round(haversine_km(u_lat, u_lon, r["lat"], r["lon"]), 1)
            if pd.notna(r["lat"]) and pd.notna(r["lon"]) else 9999.0,
            axis=1
        )
        if len(clean_input) >= 6:
            filtered_df.loc[filtered_df["clean_postal"] == clean_input, "distance_km"] = 0.0

        filtered_df = filtered_df[filtered_df["distance_km"] <= max_distance]
        filtered_df = filtered_df.sort_values(by=["distance_km", "Facility_Name"])
        has_distance = True
    else:
        filtered_df = filtered_df[filtered_df["clean_postal"].str.startswith(clean_input)]
        if filtered_df.empty:
            st.sidebar.warning(f"Postal prefix '{user_fsa}' isn't in our coordinate table yet. Try searching by City instead!")

# Top Metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric(t["m1"], len(filtered_df))
col2.metric(t["m2"], len(filtered_df[filtered_df["Wait_Time"] == "0 to 2 weeks"]))
col3.metric(t["m3"], len(filtered_df[filtered_df["Booking_Method"] == "Direct Web Form"]))
col4.metric(t["m4"], len(filtered_df[filtered_df["Facility_Type"] == "Hospital"]))


# Interactive Map Section
st.subheader("Interactive Clinic Map")
map_df = filtered_df.dropna(subset=["lat", "lon"]).copy()

if not map_df.empty:
    color_map = {
        "Direct Web Form": "#FF4B4B",
        "Request Form": "#1E88E5",
        "Phone Only": "#757575"
    }
    map_df["color"] = map_df["Booking_Method"].map(color_map).fillna("#1E88E5")
    st.map(map_df, latitude="lat", longitude="lon", color="color", size=35)
    st.caption("🔴 Direct Web Booking Portal   |   🔵 Online Request Form   |   ⚪ Phone Booking")
else:
    st.info("No clinics found within that distance—try increasing the Search Radius in the sidebar.")

st.divider()

# Pagination setup (10 clinics per page)
PAGE_SIZE = 10
total_items = len(filtered_df)
total_pages = max(1, math.ceil(total_items / PAGE_SIZE))

if "page_num" not in st.session_state:
    st.session_state.page_num = 1
if st.session_state.page_num > total_pages:
    st.session_state.page_num = 1

start_idx = (st.session_state.page_num - 1) * PAGE_SIZE
page_df = filtered_df.iloc[start_idx : start_idx + PAGE_SIZE]

for _, row in page_df.iterrows():
    with st.container(border=True):
        left_col, right_col = st.columns([3, 1])
        with left_col:
            dist_badge = f" • 🚗 **~{row['distance_km']} km away**" if has_distance and row["distance_km"] < 9999 else ""
            st.markdown(f"### {row['Facility_Name']}")
            st.write(f"**{row['Parent_Organization']}** • `{row['Facility_Type']}` • **{row['City']}** ({row['Postal_Code']}){dist_badge}")
            st.write(f"📍 {row['Address']}  |  ⏱️ **Wait:** {row['Wait_Time']}")
            if pd.notna(row["Notes"]):
                st.caption(f"ℹ️ {row['Notes']}")
        with right_col:
            st.write(f"**{row['Booking_Method']}**")
            st.link_button(t["btn"], row["Booking_URL"], use_container_width=True)
            st.code(row["Phone"], language=None)

# Bottom Page Navigation Bar
if total_pages > 1:
    nav1, nav2, nav3 = st.columns([1, 2, 1])
    with nav1:
        if st.button(t["prev"], disabled=(st.session_state.page_num <= 1), use_container_width=True):
            st.session_state.page_num -= 1
            st.rerun()
    with nav2:
        st.markdown(f"<div style='text-align:center; padding-top:6px;'>Showing <b>{start_idx + 1}–{min(start_idx + PAGE_SIZE, total_items)}</b> of <b>{total_items}</b> (Page {st.session_state.page_num} of {total_pages})</div>", unsafe_allow_html=True)
    with nav3:
        if st.button(t["next"], disabled=(st.session_state.page_num >= total_pages), use_container_width=True):
            st.session_state.page_num += 1
            st.rerun()


st.divider()

# Accessible Data Sources & Medical Disclaimer Footer
with st.container(border=True):
    st.subheader(t["disc_hdr"])
    st.warning(t["disc_warn"])
    st.markdown(t["disc_body"])


# Log searches silently once per unique search
search_sig = f"{clean_input[:3]}|{city_search.strip().lower()}"
if (clean_input or city_search.strip()) and st.session_state.get("last_search") != search_sig:
    st.session_state.last_search = search_sig
    log_event("search", postal=clean_input, city=city_search, matches=len(filtered_df))

# Hidden Admin View (only appears when ?admin=YOUR_ADMIN_KEY is in the URL)
admin_secret = st.secrets.get("ADMIN_KEY", "")
if admin_secret and st.query_params.get("admin") == admin_secret:
    with st.expander("🔒 Private Owner Analytics (Only Visible to You)", expanded=True):
        st.success("Admin mode unlocked! All historical visits and searches are saved in your private Google Sheet.")
        st.write({
            "Selected Language": choice,
            "Postal Prefix Searched": clean_input[:3] if clean_input else "None",
            "City Filter": city_search or "None",
            "Matching Clinics Shown": len(filtered_df)
        })
