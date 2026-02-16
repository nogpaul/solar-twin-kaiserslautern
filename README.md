# ☀️ Solar Twin: Kaiserslautern (Digital Twin)

**A Containerized Geospatial Pipeline for Urban Solar Energy Potential.**

![Status](https://img.shields.io/badge/Status-Production-green)
![Docker](https://img.shields.io/badge/Docker-Compose-blue)
![Stack](https://img.shields.io/badge/Tech-PostGIS%20|%20GDAL%20|%20Streamlit-orange)

## 🎯 What is this?
This is a portfolio project demonstrating a scalable **Extract-Load-Transform (ELT)** pipeline for renewable energy planning. 
It ingests raw LiDAR data (DSM) and OpenStreetMap vectors to create a "Digital Twin" of Kaiserslautern, Germany. It simulates physics (winter shadows, roof slope) to identify high-ROI rooftops for solar installation.

## 🏗️ Architecture
* **Ingestion:** Fetches LiDAR tiles from *OpenData RLP* and Buildings from *OSM*.
* **Physics Engine:** Custom Ray-Marching algorithm (NumPy) simulates Winter Solstice shadows (Dec 21).
* **Database:** Streams processed results into **PostgreSQL/PostGIS** to handle city-scale data without RAM bottlenecks.
* **Visualization:** Interactive **Streamlit** dashboard connected directly to the live database.

## 🚀 How to Run (The "One-Click" Method)

### Prerequisites
* [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running.

### Quick Start
1.  **Clone the repository:**
    ```bash
    git clone [https://github.com/nogpaul/solar-twin-kaiserslautern.git](git@github.com:nogpaul/solar-twin-kaiserslautern.git)
    cd solar-twin-kl
    ```

2.  **Start the Engine:**
    ```bash
    docker-compose up --build
    ```
    *Wait for the containers to build. This may take 5-10 minutes on the first run as it compiles GDAL.*

3.  **Access the Dashboard:**
    Open your browser to: **[http://localhost:8501](http://localhost:8501)**

4.  **Process Data:**
    Inside the container terminal (or via a separate shell), trigger the pipeline:
    ```bash
    # Open a shell inside the running app container
    docker exec -it solar_app /bin/bash
    
    # Run the orchestration (Downloads -> Processes -> Database)
    python src/orchestrate.py
    ```

## 🛠️ Tech Stack
* **Language:** Python 3.10
* **Geospatial:** GDAL, Rasterio, GeoPandas, Shapely
* **Database:** PostGIS (PostgreSQL 15)
* **Frontend:** Streamlit, Folium
* **Infrastructure:** Docker Compose

---
*Built by [Your Name] as a specialized Geospatial Engineering Portfolio Project.*

solar-twin-kaiserslautern/
├── .devcontainer/
│   └── Dockerfile             # The "Recipe" for the environment
├── src/
│   ├── app.py                 # The Dashboard (Frontend)
│   ├── orchestrate.py         # The Pipeline Manager (Backend)
│   ├── db_manager.py          # Database Handler
│   ├── ingest_city.py         # Data Downloader
│   ├── ingest_buildings.py    # OSM Fetcher
│   ├── calculate_features.py  # Slope/Aspect Engine
│   ├── physics_engine.py      # Shadow Simulator
│   ├── assess_potential.py    # Zonal Statistics
│   └── calculate_yield.py     # Financial Engine
├── docker-compose.yml         # The "Start Button"
└── README.md                  # The Manual