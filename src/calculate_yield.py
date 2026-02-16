import logging
import geopandas as gpd
import numpy as np
from pathlib import Path

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)

class YieldCalculator:
    def __init__(self, data_dir: str = "/workspace/data"):
        self.data_dir = Path(data_dir)

    def process_candidates(self, input_file: str):
        """
        Enriches the candidate file with Energy (MWh) and Financial (EUR) metrics.
        """
        file_path = self.data_dir / input_file
        
        if not file_path.exists():
            logger.error(f"❌ Input file not found: {input_file}")
            return

        logger.info(f"📊 Loading candidates from {input_file}...")
        gdf = gpd.read_file(file_path)
        
        # ---------------------------------------------------------
        # 1. PHYSICAL PARAMETERS (Constants for MVP)
        # ---------------------------------------------------------
        # Solar Irradiation (H) for Kaiserslautern (South Facing)
        # Source: PVGIS / Solargis 
        ANNUAL_IRRADIATION_KWH_M2 = 1100.0 
        
        # Panel Efficiency (r) - Modern Monocrystalline
        PANEL_EFFICIENCY = 0.21 
        
        # Performance Ratio (PR) - System losses
        PERFORMANCE_RATIO = 0.75 

        # ---------------------------------------------------------
        # 2. FINANCIAL PARAMETERS (Germany 2025/2026 Estimate)
        # ---------------------------------------------------------
        # Electricity Price (Savings if self-consumed)
        ELEC_PRICE_EUR_KWH = 0.32 
        
        # Feed-in Tariff (If sold to grid)
        FEED_IN_TARIFF = 0.082
        
        # Self-Consumption Ratio (How much do they use vs sell?)
        # Typical household with battery: 60% self-use
        SELF_USE_RATIO = 0.60 

        # ---------------------------------------------------------
        # 3. CALCULATIONS
        # ---------------------------------------------------------
        logger.info("⚡ Calculating Energy Yield...")
        
        # Formula: E = A * r * H * PR
        gdf['potential_generation_kwh'] = (
            gdf['viable_solar_area_m2'] * PANEL_EFFICIENCY * ANNUAL_IRRADIATION_KWH_M2 * PERFORMANCE_RATIO
        )

        # Convert to MWh for easier reading
        gdf['potential_generation_mwh'] = gdf['potential_generation_kwh'] / 1000.0

        logger.info("💰 Calculating Financial Returns...")
        
        # Mixed Revenue Model: (Self-Use * Savings) + (Export * Tariff)
        gdf['annual_revenue_eur'] = (
            (gdf['potential_generation_kwh'] * SELF_USE_RATIO * ELEC_PRICE_EUR_KWH) +
            (gdf['potential_generation_kwh'] * (1 - SELF_USE_RATIO) * FEED_IN_TARIFF)
        )

        # ROI Estimation (Roughly)
        # Installation Cost ~ 1200 EUR per kWp
        # System Size (kWp) = Area * Efficiency
        gdf['system_size_kwp'] = gdf['viable_solar_area_m2'] * PANEL_EFFICIENCY
        gdf['est_install_cost_eur'] = gdf['system_size_kwp'] * 1200.0
        
        # Simple Payback Period (Years) = Cost / Annual Revenue
        gdf['payback_years'] = gdf['est_install_cost_eur'] / gdf['annual_revenue_eur']

        # ---------------------------------------------------------
        # 4. SAVE
        # ---------------------------------------------------------
        output_file = input_file.replace(".gpkg", "_enriched.gpkg")
        output_path = self.data_dir / output_file
        
        logger.info(f"💾 Saving enriched data to {output_file}")
        gdf.to_file(output_path, driver="GPKG")
        
        # Summary Stats
        total_mwh = gdf['potential_generation_mwh'].sum()
        logger.info("-" * 30)
        logger.info(f"🌞 Total Potential Power: {total_mwh:.2f} MWh/year")
        logger.info(f"🏠 Average Payback Period: {gdf['payback_years'].median():.1f} years")
        logger.info("-" * 30)

if __name__ == "__main__":
    # CONFIGURATION
    # Use the file generated in the previous step
    TARGET_FILE = "dom1_32_405_5475_1_rp_2022_solar_candidates.gpkg"

    calculator = YieldCalculator()
    calculator.process_candidates(TARGET_FILE)