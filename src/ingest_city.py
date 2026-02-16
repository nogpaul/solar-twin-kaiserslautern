import os
import requests
import logging
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import osmnx as ox
from shapely.geometry import box, Point

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)

class CityIngestor:
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def get_city_bounds(self, city_name: str = "Kaiserslautern, Germany"):
        """Fetches the bounding box of the city from OSM."""
        logger.info(f"🌍 Fetching boundary for: {city_name}")
        try:
            # We use osmnx to geocode the city to a GeoDataFrame
            city_gdf = ox.geocode_to_gdf(city_name)
            
            # Reproject to our working CRS (UTM 32N / EPSG:25832) to match the filenames
            city_gdf_utm = city_gdf.to_crs(epsg=25832)
            
            # Get the total bounds (minx, miny, maxx, maxy)
            bounds = city_gdf_utm.total_bounds
            logger.info(f"   Bounds (UTM): {bounds}")
            return box(*bounds) # Returns a Shapely Polygon of the BBox
            
        except Exception as e:
            logger.error(f"❌ Failed to get city bounds: {e}")
            return None

    def parse_and_download(self, meta_url: str, city_bbox, limit: int = 5):
        """
        Parses the metalink and downloads tiles that intersect the city.
        limit: Max number of tiles to download (to save time during dev).
        """
        logger.info("🔍 Parsing Metalink...")
        try:
            r = requests.get(meta_url)
            root = ET.fromstring(r.content)
            
            download_count = 0
            
            # Namespace-agnostic search
            for url_tag in root.findall(".//{*}url"):
                file_url = url_tag.text
                filename = file_url.split('/')[-1]
                
                # Regex to extract coordinates from filename
                # Pattern: dom1_32_<EASTING_KM>_<NORTHING_KM>_1_rp...
                # Example: dom1_32_405_5475_1_rp.tif
                match = re.search(r"32_(\d{3})_(\d{4})", filename)
                
                if match:
                    # The filename coordinates are in Kilometers (e.g., 405 -> 405000 meters)
                    east_km = int(match.group(1))
                    north_km = int(match.group(2))
                    
                    # Convert to Meters (Corner of the tile)
                    tile_x = east_km * 1000
                    tile_y = north_km * 1000
                    
                    # Create a 1km x 1km box for this tile
                    tile_poly = box(tile_x, tile_y, tile_x + 1000, tile_y + 1000)
                    
                    # Check Intersection
                    if city_bbox.intersects(tile_poly):
                        logger.info(f"🎯 Match found: {filename}")
                        self._download_file(file_url, filename)
                        
                        download_count += 1
                        if download_count >= limit:
                            logger.warning(f"🛑 Limit of {limit} tiles reached. Stopping.")
                            break
                            
        except Exception as e:
            logger.error(f"❌ Error processing metalink: {e}")

    def _download_file(self, url, filename):
        target = self.data_dir / filename
        if target.exists():
            logger.info(f"   Skipping {filename} (exists)")
            return
            
        with requests.get(url, stream=True) as r:
            with open(target, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        logger.info(f"   ✅ Downloaded {filename}")

if __name__ == "__main__":
    # CONFIGURATION
    META_URL = "https://geobasis-rlp.de/data/dom1/current/meta4/dom1_tif_07.meta4"
    CITY = "Kaiserslautern, Germany"
    
    # We set a limit of 4 tiles for this demo run so we don't wait all day.
    # In production, you would remove this limit or set it to 1000.
    # CONFIGURATION
    # Change this from 4 to 500
    TILE_LIMIT = 600

    ingestor = CityIngestor()
    bbox = ingestor.get_city_bounds(CITY)
    
    if bbox:
        ingestor.parse_and_download(META_URL, bbox, limit=TILE_LIMIT)