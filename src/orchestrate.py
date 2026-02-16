import logging
import os
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import geopandas as gpd

# Import your modules
from ingest_city import CityIngestor
from calculate_features import TerrainAnalyzer
from physics_engine import ShadowSimulator
from ingest_buildings import BuildingIngestor
from assess_potential import SolarAssessor
from calculate_yield import YieldCalculator
from db_manager import DatabaseManager 

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)

def process_and_stream_tile(tif_path: Path):
    """
    Full pipeline: Raw TIF -> Physics -> Solar Analysis -> Database -> Cleanup.
    """
    data_dir = tif_path.parent
    stem = tif_path.stem
    filename = tif_path.name
    
    logger.info(f"🚀 Processing Stream: {stem}")
    
    try:
        # 1. Physics & Terrain (The Heavy Lifting)
        TerrainAnalyzer(str(data_dir)).process_dsm(filename)
        ShadowSimulator(str(data_dir)).calculate_cast_shadows(filename)
        
        # 2. Building Extraction
        BuildingIngestor(str(data_dir)).fetch_buildings_for_raster(filename)
        
        # 3. Solar Analysis
        assessor = SolarAssessor(str(data_dir))
        assessor.calculate_viable_area(stem)
        
        # 4. Financials
        candidate_file = f"{stem}_solar_candidates.gpkg"
        enriched_file = None
        
        if (data_dir / candidate_file).exists():
            y_calc = YieldCalculator(str(data_dir))
            y_calc.process_candidates(candidate_file)
            enriched_file = data_dir / f"{stem}_solar_candidates_enriched.gpkg"
        
        # 5. STREAM TO DATABASE (The New Standard)
        if enriched_file and enriched_file.exists():
            gdf = gpd.read_file(enriched_file)
            
            # Clean columns (The Whitelist Fix)
            keep_cols = [
                'geometry', 'addr:street', 'addr:housenumber', 
                'viable_solar_area_m2', 'potential_generation_mwh', 
                'payback_years', 'est_install_cost_eur'
            ]
            final_cols = [c for c in keep_cols if c in gdf.columns]
            clean_gdf = gdf[final_cols].copy()
            
            # PUSH TO POSTGIS
            db = DatabaseManager()
            db.write_batch(clean_gdf, "solar_buildings")
            
        # 6. CLEANUP (The "Streaming" Effect)
        # Delete intermediate files to free space
        for f in data_dir.glob(f"{stem}*"):
            f.unlink() # Delete file
        logger.info(f"🧹 Cleaned up artifacts for {stem}")
        
        return True

    except Exception as e:
        logger.error(f"❌ Failed stream for {stem}: {e}")
        return False

if __name__ == "__main__":
    # CONFIGURATION
    TILE_LIMIT = 500 # Set high, we process one by one
    CITY = "Kaiserslautern, Germany"
    META_URL = "https://geobasis-rlp.de/data/dom1/current/meta4/dom1_tif_07.meta4"
    
    # 1. Ingest (We still need to find the URLs)
    ingestor = CityIngestor()
    bbox = ingestor.get_city_bounds(CITY)
    
    # NOTE: In a true streaming architecture, we would yield URLs one by one.
    # For now, we download the TIFs, but process/delete them immediately.
    ingestor.parse_and_download(META_URL, bbox, limit=TILE_LIMIT)
    
    # 2. Process
    # 2. Process
    data_path = Path("/workspace/data")
    
    # Grab ALL tifs initially
    all_tifs = list(data_path.glob("dom1_32_*_1_rp*.tif"))
    
    # FILTER: Exclude any file that has _, _slope, _aspect, or _shadow in the suffix
    # The raw files look like 'dom1_32_405_5475_1_rp_2022.tif'
    # The junk files look like 'dom1_32_405_5475_1_rp_2022_slope.tif'
    
    raw_tifs = []
    for p in all_tifs:
        # Check if it's a derivative file
        if "slope" in p.name or "aspect" in p.name or "shadow" in p.name:
            continue
        raw_tifs.append(p)
    
    logger.info(f"🌊 Starting Streaming Pipeline for {len(raw_tifs)} RAW tiles...")
    
    # Process sequentially or parallel (Sequential is safer for DB locks initially)
    for tif in raw_tifs:
        process_and_stream_tile(tif)

    logger.info("🏁 Pipeline Complete. Data is in PostGIS.")