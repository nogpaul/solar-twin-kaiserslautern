import streamlit as st
import geopandas as gpd
import folium
from streamlit_folium import st_folium
from sqlalchemy import create_engine
import os

# 1. DB Connection
# We use the service name 'db' from docker-compose
DB_URL = os.getenv("DATABASE_URL", "postgresql://solar_user:solar_password@db:5432/solar_city")
engine = create_engine(DB_URL)

@st.cache_data
def load_data_from_db():
    """
    Loads the entire dataset from PostGIS once and caches it.
    Filtering happens in Python to allow fast interactivity without re-querying DB.
    """
    query = "SELECT * FROM solar_buildings"
    
    try:
        # Read PostGIS directly
        gdf = gpd.read_postgis(query, engine, geom_col='geometry')
        
        # --- ROBUSTNESS FIXES ---
        
        # 1. Create the ID for the Map (CRITICAL FIX)
        gdf = gdf.reset_index(drop=False)
        gdf['map_id'] = gdf.index.astype(str)

        # 2. Handle Missing Strings for Tooltips
        if 'addr:street' not in gdf.columns: 
            gdf['addr:street'] = "Unknown"
        gdf['addr:street'] = gdf['addr:street'].fillna("Unknown")

        if 'addr:housenumber' not in gdf.columns: 
            gdf['addr:housenumber'] = ""
        gdf['addr:housenumber'] = gdf['addr:housenumber'].fillna("")

        return gdf

    except Exception as e:
        st.error(f"Database Error: {e}")
        return None

def main():
    st.set_page_config(layout="wide", page_title="Solar Twin: Enterprise")
    st.title("☀️ Solar Twin: Enterprise Edition")
    st.markdown("**Source:** PostGIS Database | **Status:** Live Connection")

    # Load Data (Cached)
    gdf = load_data_from_db()
    
    if gdf is None or gdf.empty:
        st.warning("No data found in database. Run 'src/orchestrate.py' first.")
        return

    # --- SIDEBAR CONTROLS ---
    st.sidebar.header("🔍 Database Filters")

    # 1. STREET SELECTOR
    all_streets = sorted(gdf['addr:street'].unique().tolist())
    if "Unknown" in all_streets:
        all_streets.remove("Unknown")
        all_streets.append("Unknown")
        
    search_street = st.sidebar.selectbox(
        "📍 Select Street:", 
        options=["All Streets"] + all_streets
    )

    # 2. POWER SLIDER
    # Safely get max value, default to 10 if empty
    max_val = float(gdf['potential_generation_mwh'].max()) if not gdf.empty else 10.0
    
    min_power = st.sidebar.slider(
        "⚡ Min. Potential (MWh/yr)", 
        0.0, 
        max_val, 
        1.0
    )

    # --- FILTERING LOGIC ---
    filtered_gdf = gdf.copy()

    # Filter by Power
    filtered_gdf = filtered_gdf[filtered_gdf['potential_generation_mwh'] >= min_power]

    # Filter by Street
    if search_street != "All Streets":
        filtered_gdf = filtered_gdf[filtered_gdf['addr:street'] == search_street]

    # --- METRICS ---
    st.sidebar.markdown("---")
    st.sidebar.metric("Buildings Matched", len(filtered_gdf))
    st.sidebar.metric("Total Potential", f"{filtered_gdf['potential_generation_mwh'].sum():,.0f} MWh")

    if filtered_gdf.empty:
        st.info("No buildings match your criteria.")
        return

    # --- MAP ---
    # Reproject to Web Mercator (Lat/Lon)
    map_gdf = filtered_gdf.to_crs(epsg=4326)
    
    center_lat = map_gdf.geometry.centroid.y.mean()
    center_lon = map_gdf.geometry.centroid.x.mean()
    
    zoom = 18 if search_street != "All Streets" else 14
    
    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom, tiles="CartoDB positron")

    # Choropleth (Color by Power)
    folium.Choropleth(
        geo_data=map_gdf,
        data=map_gdf,
        columns=['map_id', 'potential_generation_mwh'], # Now 'map_id' exists!
        key_on='feature.properties.map_id',
        fill_color='YlOrRd',
        fill_opacity=0.8,
        line_opacity=0.2,
        legend_name='Potential (MWh)'
    ).add_to(m)

    # Tooltip
    tooltip_fields = ['addr:street', 'addr:housenumber', 'viable_solar_area_m2', 'potential_generation_mwh', 'payback_years']
    aliases = ['Street:', 'No:', 'Area (m²):', 'Potential (MWh):', 'Payback (Yrs):']
    
    folium.features.GeoJson(
        map_gdf,
        style_function=lambda x: {'fillColor': '#ffffff', 'color':'#000000', 'fillOpacity': 0.01, 'weight': 0.1},
        highlight_function=lambda x: {'fillColor': '#000000', 'color':'#000000', 'fillOpacity': 0.50, 'weight': 0.1},
        tooltip=folium.features.GeoJsonTooltip(fields=tooltip_fields, aliases=aliases)
    ).add_to(m)

    st_folium(m, width=1200, height=700)

if __name__ == "__main__":
    main()