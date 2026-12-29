import math
import urllib.parse
from datetime import datetime
from pathlib import Path
import pandas as pd
import pydeck as pdk
import streamlit as st

st.set_page_config(
    page_title="Book My Mammo Ontario | OBSP Mammogram Locations & Wait Times",
    page_icon="🩺",
    layout="wide",
    menu_items={
        "About": "Search 270+ Ontario Breast Screening Program (OBSP) hospitals and clinics by postal code, compare wait times, and access direct self-referral booking portals."
    }
)

import streamlit.components.v1 as components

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

# Log clinic portal click and forward visitor straight to the booking URL
if "go" in st.query_params and "clinic" in st.query_params:
    target_portal = st.query_params["go"]
    clicked_clinic = st.query_params["clinic"]
    log_event("portal_click", postal=st.query_params.get("p", ""), city=clicked_clinic, matches=1)
    st.markdown(f'<meta http-equiv="refresh" content="0; url={target_portal}">', unsafe_allow_html=True)
    st.stop()


st.title(t["title"])
st.caption(t["sub"])
st.markdown(
    "Find **Ontario Breast Screening Program (OBSP)** hospitals and diagnostic imaging clinics near you. "
    "Search by Ontario postal code (Toronto, Markham, Mississauga, Brampton, Ottawa, Hamilton, London, Sudbury, Thunder Bay, and more) "
    "to compare wait times and book a routine screening mammogram (ages 40–74, covered by OHIP)."
)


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

last_updated = datetime.fromtimestamp(CSV_PATH.stat().st_mtime).strftime("%Y-%m-%d")
st.info(t["refreshed"].format(date=last_updated))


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
    "K1E": (45.4715, -75.5125),     # Simcoe-Muskoka, Dufferin, Grey-Bruce & Halton
    "L9R": (44.1536, -79.8669), "L4M": (44.4119, -79.6683), "P1L": (45.0419, -79.3119),
    "L3Z": (44.1153, -79.5631), "L7E": (43.8769, -79.7331), "L9Y": (44.4981, -80.2281),
    "L7G": (43.6481, -79.9281), "P1H": (45.3281, -79.2181), "L4P": (44.2381, -79.4581),
    "L4R": (44.7481, -79.8881), "L9T": (43.5181, -79.8781), "L6M": (43.4481, -79.7681),
    "L6L": (43.3981, -79.7181), "L9W": (43.9181, -80.0981), "L3V": (44.6081, -79.4181),
    "L0G": (44.0219, -79.8081), "L8B": (43.3319, -79.8981),
    # Eastern Ontario (Kingston, Peterborough, Belleville, Cornwall, Ottawa Valley)
    "K7S": (45.4347, -76.3519), "K0J": (45.4881, -77.6781), "K8N": (44.1628, -77.3832),
    "L1C": (43.9119, -78.6881), "K6V": (44.5881, -75.6881), "K0L": (44.3081, -77.7981),
    "K9A": (43.9681, -78.1681), "K6H": (45.0281, -74.7281), "L1E": (43.9119, -78.7881),
    "K0M": (45.0481, -78.5081), "K6A": (45.6081, -74.6081), "K2L": (45.3081, -75.8981),
    "K2M": (45.2881, -75.8781), "K0G": (45.0181, -75.6481), "K7K": (44.2581, -76.4881),
    "K9V": (44.3581, -78.7481), "K7R": (44.2481, -76.9581), "K1C": (45.4781, -75.5281),
    "L1H": (43.8881, -78.8681), "L1G": (43.9081, -78.8681), "K8A": (45.8281, -77.1181),
    "K7H": (44.8981, -76.2481), "K9J": (44.3081, -78.3281), "K0K": (44.0081, -77.1481),
    "L1A": (43.9581, -78.2981), "L9L": (44.1081, -78.9481), "K7V": (45.4781, -76.6881),
    "K4K": (45.5481, -75.2981), "K8V": (44.1081, -77.5781), "L9P": (44.1081, -79.1281),
    "L1M": (43.9681, -78.9581), "K0C": (45.0881, -75.3581),
    # Southwestern Ontario & Niagara (KW, Guelph, Windsor, Sarnia, St. Catharines)
    "N0R": (42.2919, -82.7119), "N3R": (43.1481, -80.2681), "L7M": (43.3881, -79.7981),
    "L7R": (43.3281, -79.8081), "L7C": (43.7581, -79.8481), "N1R": (43.3681, -80.3181),
    "N7L": (42.4081, -82.1981), "L9H": (43.2681, -79.9581), "N1A": (42.9081, -79.6181),
    "N0B": (43.7781, -80.0681), "N1M": (43.7081, -80.3781), "N7A": (43.7481, -81.7081),
    "L3M": (43.1981, -79.5581), "N1G": (43.5181, -80.2281), "N1E": (43.5581, -80.2481),
    "N1H": (43.5481, -80.2581), "N0A": (42.9681, -80.0581), "L8V": (43.2381, -79.8481),
    "L8L": (43.2581, -79.8481), "L8N": (43.2415, -79.8825), "N4N": (44.1581, -81.0281),
    "N2Z": (44.1781, -81.6381), "N2M": (43.4481, -80.5081), "N2A": (43.4281, -80.4381),
    "N8H": (42.0581, -82.5981), "N4W": (43.7381, -80.9581), "N6E": (42.9481, -81.2281),
    "N6B": (42.9881, -81.2381), "N6G": (43.0081, -81.3081), "N6H": (42.9881, -81.2881),
    "N3A": (43.3781, -80.7181), "L2H": (43.0881, -79.1181), "L2E": (43.0981, -79.0881),
    "N4K": (44.5681, -80.9181), "N3L": (43.1981, -80.3881), "N7V": (42.9981, -82.4081),
    "N7T": (42.9781, -82.3881), "N3Y": (42.8381, -80.3081), "L2N": (43.1981, -79.2481),
    "L2M": (43.1781, -79.2281), "L2S": (43.1481, -79.2781), "N5R": (42.7781, -81.1981),
    "L8J": (43.2081, -79.7081), "N5A": (43.3681, -80.9781), "N7G": (42.9581, -81.6181),
    "N3N": (42.3181, -82.8881), "N4G": (42.8681, -80.7281), "N0G": (44.1281, -81.1481),
    "N2J": (43.4781, -80.5281), "N2T": (43.4481, -80.5781), "L3B": (42.9881, -79.2481),
    "N8T": (42.3181, -82.9381), "N8X": (42.2981, -83.0181), "N8W": (42.2981, -82.9981),
    "N4V": (43.1281, -80.7581),
    # Northern Ontario (North East & North West)
    "P9A": (48.6081, -93.3981), "P0L": (49.6881, -83.6681), "P5N": (49.4181, -82.4281),
    "P9N": (49.7681, -94.4881), "P2N": (48.1481, -80.0381), "P0J": (47.5081, -79.6781),
    "P1B": (46.3181, -79.4581), "P2A": (45.3481, -80.0381), "P6B": (46.5281, -84.3181),
    "P8T": (50.0981, -91.9181), "P2B": (46.3681, -79.9281), "P3E": (46.4781, -80.9981),
    "P3C": (46.4981, -81.0081), "P7A": (48.4381, -89.2281), "P7B": (48.4281, -89.2681),
    "P4N": (48.4781, -81.3281)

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

only_wheelchair = st.sidebar.checkbox("♿ Wheelchair Accessible Only", value=False)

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

if only_wheelchair:
    filtered_df = filtered_df[filtered_df["Notes"].str.contains("Wheelchair accessible", case=False, na=False)]

if city_search:
    q = city_search.strip()
    filtered_df = filtered_df[
        filtered_df["City"].str.contains(q, case=False, na=False) |
        filtered_df["Facility_Name"].str.contains(q, case=False, na=False)
    ]

# Main Search Bar (Always visible on both Mobile & Desktop)
s_col1, s_col2 = st.columns([2, 1])
with s_col1:
    postal_search = st.text_input(
        t["postal"],
        placeholder="e.g. L3R 0W7, L3R0W7, or L3R"
    )
with s_col2:
    max_distance = st.selectbox(
        t["rad"],
        options=[5, 10, 15, 25, 50, 500],
        index=2,
        format_func=lambda x: "All Ontario" if x == 500 else f"Within {x} km"
    )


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


# Interactive Map Section (Hover for summary + Click to inspect clinic)
st.subheader("Interactive Clinic Map")
map_df = filtered_df.dropna(subset=["lat", "lon"]).copy()

if not map_df.empty:
    rgb_map = {
        "Direct Web Form": [255, 75, 75, 220],
        "Request Form": [30, 136, 229, 220],
        "Phone Only": [117, 117, 117, 210]
    }
    map_df["rgb"] = map_df["Booking_Method"].map(rgb_map).apply(
        lambda x: x if isinstance(x, list) else [30, 136, 229, 220]
    )
    map_df["dist_label"] = (
        map_df["distance_km"].apply(lambda d: f" (~{d} km away)" if d < 9999 else "")
        if has_distance and "distance_km" in map_df.columns
        else ""
    )

    view_state = pdk.ViewState(
        latitude=float(map_df["lat"].mean()),
        longitude=float(map_df["lon"].mean()),
        zoom=10 if has_distance else 6,
        pitch=0
    )

    scatter_layer = pdk.Layer(
        "ScatterplotLayer",
        id="clinics",
        data=map_df,
        get_position=["lon", "lat"],
        get_fill_color="rgb",
        get_radius=450 if has_distance else 2500,
        radius_min_pixels=6,
        radius_max_pixels=16,
        pickable=True,
        auto_highlight=True,
    )

    tooltip = {
        "html": (
            "<b>{Facility_Name}</b>{dist_label}<br/>"
            "📍 {Address}<br/>"
            "⏱️ <b>Wait:</b> {Wait_Time} &nbsp;|&nbsp; 📋 {Booking_Method}"
        ),
        "style": {
            "backgroundColor": "#1e293b",
            "color": "white",
            "fontSize": "13px",
            "padding": "10px",
            "borderRadius": "8px"
        }
    }

    map_event = st.pydeck_chart(
        pdk.Deck(
            layers=[scatter_layer],
            initial_view_state=view_state,
            tooltip=tooltip,
            map_style=None
        ),
        on_select="rerun",
        selection_mode="single-object"
    )
    st.caption("🔴 Direct Web Booking Portal   |   🔵 Online Request Form   |   ⚪ Phone Booking  •  *Hover over any dot for details, or click a dot to open its booking card below.*")

    # Show spotlight card when a visitor clicks a dot on the map
    selected_objs = map_event.selection.get("objects", {}).get("clinics", []) if map_event and hasattr(map_event, "selection") else []
    if selected_objs:
        picked = selected_objs[0]
        with st.container(border=True):
            sc1, sc2 = st.columns([3, 1])
            with sc1:
                st.markdown(f"#### 🎯 Selected on Map: {picked['Facility_Name']}")
                st.write(f"📍 {picked['Address']}  |  ⏱️ **Wait:** {picked['Wait_Time']}  |  📞 `{picked['Phone']}`")
                if picked.get("Notes"):
                    st.caption(f"ℹ️ {picked['Notes']}")
            with sc2:
                st.write(f"**{picked['Booking_Method']}**")
                pick_params = urllib.parse.urlencode({
                    "go": picked["Booking_URL"],
                    "clinic": picked["Facility_Name"],
                    "p": clean_input[:3] if clean_input else ""
                })
                st.link_button(t["btn"], f"?{pick_params}", use_container_width=True)
                pick_phone = "".join(ch for ch in str(picked.get("Phone", "")) if ch.isdigit())[:10]
                if len(pick_phone) == 10:
                    st.markdown(f"[📞 Tap to Call](tel:+1{pick_phone})")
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
            track_params = urllib.parse.urlencode({
                "go": row["Booking_URL"],
                "clinic": row["Facility_Name"],
                "p": clean_input[:3] if clean_input else ""
            })
            st.link_button(t["btn"], f"?{track_params}", use_container_width=True)
            st.code(row["Phone"], language=None)
            clean_phone = "".join(ch for ch in str(row["Phone"]) if ch.isdigit())[:10]
            if len(clean_phone) == 10:
                st.markdown(f"[📞 Tap to Call](tel:+1{clean_phone})")

            st.link_button(t["btn"], f"?{track_params}", use_container_width=True)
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
try:
    admin_secret = st.secrets.get("ADMIN_KEY", "")
    tracker_url = st.secrets.get("TRACKER_URL", "")
    if admin_secret and st.query_params.get("admin") == admin_secret:
        with st.expander("🔒 Private Owner Analytics Dashboard", expanded=True):
            if st.button("🔄 Refresh Live Stats"):
                st.rerun()

            raw = urllib.request.urlopen(tracker_url, timeout=5).read().decode("utf-8")
            rows = json.loads(raw)

            if len(rows) > 1:
                stats_df = pd.DataFrame(rows[1:], columns=rows[0])

                a1, a2, a3, a4 = st.columns(4)
                a1.metric("Total Page Visits", len(stats_df[stats_df["Event"] == "page_visit"]))
                a2.metric("Total Searches", len(stats_df[stats_df["Event"] == "search"]))
                a3.metric("Portal Clicks", len(stats_df[stats_df["Event"] == "portal_click"]))
                a4.metric("Languages Used", stats_df["Language"].nunique())

                clicks_df = stats_df[stats_df["Event"] == "portal_click"]
                if not clicks_df.empty:
                    st.markdown("**Top Clicked Clinics & Booking Portals**")
                    st.bar_chart(clicks_df["City_Query"].value_counts().head(10))

                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Visits & Searches by Language**")
                    st.bar_chart(stats_df["Language"].value_counts())
                with c2:
                    st.markdown("**Top Searched Postal Prefixes**")
                    postals = stats_df[stats_df["Postal_Prefix"].astype(str).str.strip() != ""]["Postal_Prefix"]
                    if not postals.empty:
                        st.bar_chart(postals.value_counts().head(10))
                    else:
                        st.caption("No postal code searches logged yet.")

                st.markdown("**Recent Activity Log (Last 15 Events)**")
                st.dataframe(stats_df.tail(15).iloc[::-1], use_container_width=True)
            else:
                st.info("No visits logged yet—open your public link in another tab to generate your first data point!")
except Exception as e:
    if st.query_params.get("admin"):
        st.warning(f"Admin analytics notice: {e}")
