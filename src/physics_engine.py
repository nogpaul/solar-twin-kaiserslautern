import numpy as np
import rasterio
import logging
from pathlib import Path
from scipy.ndimage import rotate

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)

class ShadowSimulator:
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = Path(data_dir)

    def calculate_cast_shadows(self, dsm_filename: str):
        """
        Simulates cast shadows for Winter Solstice Noon (Dec 21).
        Returns a boolean mask: 1 = Lit, 0 = Shadow.
        """
        input_path = self.data_dir / dsm_filename
        
        if not input_path.exists():
            return None

        with rasterio.open(input_path) as src:
            dsm = src.read(1)
            profile = src.profile
            resolution = src.res[0] # Assume square pixels (1m)

        # ---------------------------------------------------------
        # PHYSICS CONFIGURATION (Kaiserslautern Dec 21)
        # ---------------------------------------------------------
        SUN_ALTITUDE_DEG = 19.0
        SUN_AZIMUTH_DEG = 180.0 # South
        
        # Calculate shadow length factor: tan(alpha) = Height / Shadow_Length
        # So: Shadow_Length = Height / tan(alpha)
        # We need the ratio of Height to Distance: tan(alpha)
        tan_sun = np.tan(np.deg2rad(SUN_ALTITUDE_DEG))

        logger.info(f"🌑 Simulating shadows for {dsm_filename}...")
        logger.info(f"   Sun Altitude: {SUN_ALTITUDE_DEG}° (Winter Solstice)")

        # ---------------------------------------------------------
        # THE RAY CASTER (Optimized South-North Sweep)
        # ---------------------------------------------------------
        # Since Sun is South (180), shadows are cast North (0).
        # We iterate from bottom (max Y index) to top (0 index).
        
        rows, cols = dsm.shape
        shadow_mask = np.ones_like(dsm, dtype=np.uint8) # Start assuming everything is lit
        
        # We track the "current horizon height" for every column
        # Initialize with the elevation of the first row (Southernmost)
        current_horizon = dsm[-1, :].copy()
        
        # Iterate from South (bottom row - 2) to North (top row 0)
        # We use a step of -1 to go backwards through rows
        for r in range(rows - 2, -1, -1):
            # 1. Decay the horizon height due to distance
            # As we move 1 pixel North (away from sun), the "shadow plane" drops by tan(alpha) * resolution
            current_horizon -= (resolution * tan_sun)
            
            # 2. Get current ground/roof height
            current_ground = dsm[r, :]
            
            # 3. Check for Shadow
            # If the ground is LOWER than the horizon, it's in shadow
            # We use a small buffer (0.5m) to avoid self-shadowing noise on flat ground
            in_shadow = current_ground < (current_horizon - 0.5)
            shadow_mask[r, :][in_shadow] = 0 # Set to 0 (Dark)
            
            # 4. Update Horizon
            # The new horizon is the MAX of the current horizon and the current object height
            # This "casts" the shadow of the current building onto the next row
            current_horizon = np.maximum(current_horizon, current_ground)

        # ---------------------------------------------------------
        # SAVE RESULT
        # ---------------------------------------------------------
        output_filename = f"{input_path.stem}_winter_shadow.tif"
        output_path = self.data_dir / output_filename
        
        # Update profile to be Byte (0/1) instead of Float
        profile.update(dtype=rasterio.uint8, count=1, nodata=None)
        
        with rasterio.open(output_path, 'w', **profile) as dst:
            dst.write(shadow_mask, 1)
            
        logger.info(f"✅ Shadow simulation complete: {output_filename}")
        return output_filename

if __name__ == "__main__":
    # Test on one file
    TARGET_FILE = "dom1_32_405_5475_1_rp_2022.tif"
    sim = ShadowSimulator()
    sim.calculate_cast_shadows(TARGET_FILE)