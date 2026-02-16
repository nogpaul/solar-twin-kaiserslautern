# Base image: Mambaforge
FROM condaforge/mambaforge:latest

ENV DEBIAN_FRONTEND=noninteractive

# Install basic system tools
RUN apt-get update && apt-get install -y \
    git \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create the conda environment
# REMOVED: richdem, python-pdal (we'll add pdal back later if needed for point clouds)
# ADDED: xarray, rioxarray, xarray-spatial
RUN mamba create -n solar-env -c conda-forge -y \
    python=3.10 \
    gdal \
    pdal \
    python-pdal \
    geopandas \
    rasterio \
    shapely \
    numpy \
    scipy \
    jupyterlab \
    matplotlib \
    requests \
    osmnx \
    pyproj \
    streamlit \
    folium \
    streamlit-folium \
    psycopg2 \
    sqlalchemy \
    geoalchemy2 \
    && mamba clean --all -f -y

# Activate environment
RUN echo "source activate solar-env" >> ~/.bashrc
ENV PATH /opt/conda/envs/solar-env/bin:$PATH

WORKDIR /workspace