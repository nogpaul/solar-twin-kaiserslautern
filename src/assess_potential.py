import logging
import rasterio
import rasterio.mask
import geopandas as gpd
import numpy as np
from pathlib import Path

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)

class SolarAssessor:
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = Path(data_dir)

    def calculate_viable_area(self, raster_stem: str):
        """
        Integrates Slope, Aspect, SHADOWS, and Buildings to find viable solar area.
        """
        # 1. Define File Paths
        slope_path = self.data_dir / f"{raster_stem}_slope.tif"
        aspect_path = self.data_dir / f"{raster_stem}_aspect.tif"
        shadow_path = self.data_dir / f"{raster_stem}_winter_shadow.tif"
        buildings_path = self.data_dir / f"{raster_stem}_buildings.gpkg"

        # Check required files
        if not (slope_path.exists() and aspect_path.exists() and buildings_path.exists()):
            logger.error(f"❌ Missing core input files for {raster_stem}")
            return

        # Check optional physics files
        has_shadows = shadow_path.exists()
        if has_shadows:
            logger.info("🌑 Physics Engine: Shadow analysis enabled.")
        else:
            logger.warning("☀️ Physics Engine: No shadow map found. Assuming 100% lit.")

        # 2. Load Buildings
        gdf = gpd.read_file(buildings_path)
        if 'osm_id' not in gdf.columns:
            gdf['id'] = range(len(gdf))
        
        viable_areas = []
        mean_slopes = []

        # 3. Open Rasters (Safe Context Management)
        # We store handles in a dict to close them later
        srcs = {}
        try:
            srcs['slope'] = rasterio.open(slope_path)
            srcs['aspect'] = rasterio.open(aspect_path)
            if has_shadows:
                srcs['shadow'] = rasterio.open(shadow_path)
            
            logger.info(f"🔍 Analyzing {len(gdf)} buildings...")
            
            for idx, row in gdf.iterrows():
                try:
                    geom = [row.geometry]
                    
                    # A. MASK & READ DATA
                    # Slope
                    slope_img, _ = rasterio.mask.mask(srcs['slope'], geom, crop=True)
                    slope_data = slope_img[0]
                    
                    # Aspect
                    aspect_img, _ = rasterio.mask.mask(srcs['aspect'], geom, crop=True)
                    aspect_data = aspect_img[0]
                    
                    # Shadow (Default to 1/Lit if no file)
                    if has_shadows:
                        shadow_img, _ = rasterio.mask.mask(srcs['shadow'], geom, crop=True)
                        shadow_data = shadow_img[0]
                    else:
                        shadow_data = 1 

                    # B. FILTER LOGIC (The Physics)
                    # 1. Valid Data (Not NoData)
                    valid_pixels = (slope_data != srcs['slope'].nodata)
                    
                    # 2. Structural: Slope 10-60 degrees
                    good_slope = (slope_data > 10) & (slope_data < 60)
                    
                    # 3. Orientation: South-ish (110-250 degrees)
                    good_aspect = (aspect_data > 110) & (aspect_data < 250)
                    
                    # 4. Physics: Not in Shadow (Value == 1)
                    # If shadow_data is a scalar 1, this broadcasts correctly
                    not_shaded = (shadow_data == 1)

                    # COMBINE
                    viable_pixels = valid_pixels & good_slope & good_aspect & not_shaded

                    # C. COUNT
                    area_m2 = np.sum(viable_pixels)
                    
                    if area_m2 > 0:
                        avg_slope = np.mean(slope_data[viable_pixels])
                    else:
                        avg_slope = 0

                    viable_areas.append(area_m2)
                    mean_slopes.append(avg_slope)

                except Exception as e:
                    viable_areas.append(0)
                    mean_slopes.append(0)

        finally:
            # Close all handles
            for s in srcs.values():
                s.close()

        # 4. Save Results
        gdf['viable_solar_area_m2'] = viable_areas
        gdf['suggested_tilt'] = mean_slopes

        # Filter: Candidates > 15m^2
        solar_candidates = gdf[gdf['viable_solar_area_m2'] > 15].copy()
        
        output_file = self.data_dir / f"{raster_stem}_solar_candidates.gpkg"
        logger.info(f"💾 Saving {len(solar_candidates)} physics-verified candidates.")
        
        solar_candidates.to_file(output_file, driver="GPKG")

if __name__ == "__main__":
    TARGET_STEM = "dom1_32_405_5475_1_rp_2022"
    assessor = SolarAssessor()
    assessor.calculate_viable_area(TARGET_STEM)