import os
import logging
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
import geopandas as gpd

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        # Read config from Docker Environment Variables
        # In src/db_manager.py
# INCORRECT: ...@localhost:5432...
# CORRECT:   ...@db:5432...

        self.db_url = os.getenv("DATABASE_URL", "postgresql://solar_user:solar_password@db:5432/solar_city")
        self.engine = create_engine(self.db_url)

    def write_batch(self, gdf: gpd.GeoDataFrame, table_name: str = "solar_buildings"):
        """
        Writes a GeoDataFrame to PostGIS. Appends if table exists.
        """
        if gdf.empty:
            return
            
        try:
            # We use 'append' to continuously stream data into the same table
            gdf.to_postgis(
                table_name, 
                self.engine, 
                if_exists='append', 
                index=False,
                chunksize=1000  # Write in chunks for performance
            )
            logger.info(f"💾 Streamed {len(gdf)} records to DB table '{table_name}'")
        except Exception as e:
            logger.error(f"❌ DB Write Failed: {e}")