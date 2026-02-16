import os
import logging
import rasterio
import osmnx as ox
import geopandas as gpd
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import box

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)

class BuildingIngestor:
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = Path(data_dir)

    def fetch_buildings_for_raster(self, raster_filename: str):
        """
        Reads the bounds of a raster, fetches OSM buildings for that area,
        and saves them as a GeoPackage in the same CRS.
        """
        raster_path = self.data_dir / raster_filename
        
        if not raster_path.exists():
            logger.error(f"❌ Raster not found: {raster_path}")
            return

        # 1. Get Bounds from Raster
        logger.info(f"📏 Reading bounds from {raster_filename}...")
        with rasterio.open(raster_path) as src:
            bounds = src.bounds
            crs = src.crs
            logger.info(f"   Bounds (UTM): {bounds}")
            logger.info(f"   CRS: {crs}")

        # 2. Transform Bounds to Lat/Lon (EPSG:4326) for OSM API
        # Transformer: From Source CRS -> To Lat/Lon
        # always_xy=True ensures we get (Lon, Lat) order
        transformer = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
        
        # Transform corners
        lon_min, lat_min = transformer.transform(bounds.left, bounds.bottom)
        lon_max, lat_max = transformer.transform(bounds.right, bounds.top)
        
        logger.info(f"🌍 Transformed to Lat/Lon: {lat_min:.4f}, {lon_min:.4f} to {lat_max:.4f}, {lon_max:.4f}")

        # 3. Fetch Buildings from OpenStreetMap
        # FIX FOR OSMNX 2.0: Pass bbox as a tuple (west, south, east, north)
        # Note: osmnx 2.0 uses (left, bottom, right, top) convention
        bbox_tuple = (lon_min, lat_min, lon_max, lat_max)
        
        logger.info("🏗️  Fetching building footprints from OSM (v2.0 API)...")
        try:
            tags = {"building": True}
            # Updated Call: Passing bbox as a single tuple argument
            gdf = ox.features.features_from_bbox(bbox=bbox_tuple, tags=tags)
            
            if gdf.empty:
                logger.warning("⚠️  No buildings found in this area!")
                return

            logger.info(f"✅ Found {len(gdf)} building features.")

        except Exception as e:
            logger.error(f"❌ Failed to fetch from OSM: {e}")
            return

        # 4. Clean and Reproject
        # Keep only Polygons (drop points/lines if any)
        # In v2.0, sometimes the geometry column might be named differently, but usually it's 'geometry'
        gdf = gdf[gdf.geometry.type.isin(['Polygon', 'MultiPolygon'])]
        
        # Reproject back to the Raster's CRS (EPSG:25832)
        logger.info(f"🔄 Reprojecting buildings to {crs}...")
        gdf = gdf.to_crs(crs)
        
        # 5. Save to GeoPackage
        output_filename = raster_path.stem + "_buildings.gpkg"
        output_path = self.data_dir / output_filename
        
        logger.info(f"💾 Saving to {output_filename}...")
        gdf.to_file(output_path, driver="GPKG")
        logger.info("🏁 Building Ingestion Complete.")

if __name__ == "__main__":
    # CONFIGURATION
    # Use the same file you used for slope/aspect
    TARGET_FILE = "dom1_32_405_5475_1_rp_2022.tif"

    ingestor = BuildingIngestor()
    ingestor.fetch_buildings_for_raster(TARGET_FILE)