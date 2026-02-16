import os
import logging
from pathlib import Path
from osgeo import gdal

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

class TerrainAnalyzer:
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = Path(data_dir)
        # Enable GDAL exceptions for better error handling
        gdal.UseExceptions()

    def process_dsm(self, input_filename: str):
        """
        Loads a DSM and generates Slope and Aspect layers using native GDAL DEMProcessing.
        """
        input_path = self.data_dir / input_filename
        
        if not input_path.exists():
            logger.error(f"❌ Input file not found: {input_path}")
            return

        logger.info(f"💾 Found DSM: {input_filename}")
        
        # 1. Calculate Slope
        # GDAL returns slope in degrees by default
        slope_filename = f"{input_path.stem}_slope.tif"
        slope_path = self.data_dir / slope_filename
        
        logger.info("📐 Calculating Slope (Horn's Method)...")
        options_slope = gdal.DEMProcessingOptions(
            format="GTiff", 
            computeEdges=True,  # Fixes edge artifacts
            alg="Horn"
        )
        
        try:
            gdal.DEMProcessing(
                str(slope_path), 
                str(input_path), 
                "slope", 
                options=options_slope
            )
            logger.info(f"✅ Saved: {slope_filename}")
        except Exception as e:
            logger.error(f"❌ Failed to calculate slope: {e}")

        # 2. Calculate Aspect
        aspect_filename = f"{input_path.stem}_aspect.tif"
        aspect_path = self.data_dir / aspect_filename
        
        logger.info("🧭 Calculating Aspect...")
        options_aspect = gdal.DEMProcessingOptions(
            format="GTiff", 
            computeEdges=True,
            alg="Horn"
        )
        
        try:
            gdal.DEMProcessing(
                str(aspect_path), 
                str(input_path), 
                "aspect", 
                options=options_aspect
            )
            logger.info(f"✅ Saved: {aspect_filename}")
        except Exception as e:
            logger.error(f"❌ Failed to calculate aspect: {e}")

if __name__ == "__main__":
    # CONFIGURATION
    TARGET_FILE = "dom1_32_405_5475_1_rp_2022.tif"

    analyzer = TerrainAnalyzer()
    
    logger.info("🚀 Starting GDAL-based Geomorphometric Analysis...")
    analyzer.process_dsm(TARGET_FILE)
    logger.info("🏁 Analysis Complete.")