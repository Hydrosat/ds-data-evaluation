"""
Variable mappings for different data categories used in the downloaders.
"""

# Set to True variables you want to download

static = {
    "aw3d30": ["aw3d30-v4.1"],
    "crop-map": ["crop_map"],
    "pedotransfer": [
        "bulk_density",
        "field_capacity",
        "saturated_hydraulic_conductivity",
        "saturation",
        "wilting_point"
    ],
    "soilgrids": [
        "clay_100-200",
        "clay_15-30",
        "phh2o_100-200",
        "sand_15-30",
        "soc_100-200",
        "soc_15-30"
    ],
    "temperature-amplitude": ["temperature_amplitude"],
    "terrain": [
        "aspect",
        "slope"
    ],
    "water-retention": [
        "residual_moisture",
        "saturation", # same as pedotransfer saturation
        "van_genuchten_inverse_alpha",
        "van_genuchten_n"
    ]
}

daily_science_outputs = {
    "atmosphere": [
        "actual-vapour-pressure-daily",
        "actual-vapour-pressure",
        "air-density-daily",
        "air-density",
        "air-pressure-daily",
        "air-pressure",
        "critical-soil-moisture",
        "extraterrestrial-radiation-daily",
        "extraterrestrial-radiation-horizontal",
        "growing-degree-days-cumulative",
        "growing-degree-days",
        "heat-stress-daily",
        "heat-stress",
        "leaf-resistance-estimate-daily",
        "leaf-resistance-estimate",
        "low-light-stress-daily",
        "low-light-stress",
        "psychrometric-constant-daily",
        "psychrometric-constant",
        "reference-evapotranspiration-daily",
        "saturation-pressure-slope-daily",
        "saturation-pressure-slope",
        "saturation-vapour-pressure-daily",
        "saturation-vapour-pressure",
        "sunset-hour-angle",
        "vapour-pressure-deficit-daily",
        "vapour-pressure-deficit",
        "vapour-stress-daily",
        "vapour-stress"
        ],
    "thermal-energy-balance": [
        "atmo-stab-aerodynamic-resistance",
        "atmo-stab-latent-heat",
        "atmo-stab-sensible-heat",
        "atmo-stab-temperature-difference-dt",
        "can-res-canopy-resistance-initial",
        "can-res-canopy-resistance",
        "en-part-evaporative-fraction",
        "en-part-ground-heat-inst",
        "en-part-latent-heat-canopy",
        "en-part-latent-heat-soil",
        "en-part-latent-heat",
        "en-part-sensible-heat-inst",
        "et-day-crop-coefficient",
        "et-day-evaporation-actual-daily",
        "et-day-evapotranspiration-actual-daily",
        "et-day-evapotranspiration-potential-daily",
        "et-day-transpiration-actual-daily",
        "et-day-transpiration-potential-daily",
        "g-inst-ground-heat-inst",
        "ghf-ground-heat-daily",
        "min-can-res-minimal-canopy-resistance",
        "net-rad-longwave-radiation-incoming",
        "net-rad-longwave-radiation-outgoing",
        "net-rad-net-radiation-canopy-instant",
        "net-rad-net-radiation-daily",
        "net-rad-net-radiation-instant",
        "net-rad-net-radiation-soil-instant",
        "pot-et-latent-heat-evaporation",
        "pot-et-latent-heat-potential-transpiration",
        "pot-et-potential-evaporative-fraction",
        "swp-moisture-stress",
        "swp-soil-moisture",
    ],
    "water-balance": [
        "applied-water",
        "et-rec-canopy-resistance",
        "et-rec-crop-coefficient-unstressed",
        "et-rec-crop-coefficient",
        "et-rec-daily-stress-factors-heat-stress",
        "et-rec-daily-stress-factors-leaf-resistance-estimate",
        "et-rec-daily-stress-factors-low-light-stress",
        "et-rec-daily-stress-factors-vapour-stress",
        "et-rec-evaporation-actual-daily",
        "et-rec-evaporation-potential-daily",
        "et-rec-evapotranspiration-deficit-daily",
        "et-rec-moisture-stress-coefficient",
        "et-rec-transpiration-actual-daily",
        "et-rec-transpiration-deficit-daily",
        "et-rec-transpiration-potential-daily",
        "evap-part-alpha-applied-water",
        "evap-part-evapotranspiration-due-to-precipitation-daily",
        "evapotranspiration-actual-daily",
        "evapotranspiration-applied-water",
        "evapotranspiration-potential-daily",
        "non-th-et-actual-evapotranspiration",
        "root-depth",
        "sm-rec-soil-moisture-reconciled",
        "wb-clo-fluxes-actual-evapotranspiration",
        "wb-clo-fluxes-interception",
        "wb-clo-fluxes-irrigation",
        "wb-clo-fluxes-percolation",
        "wb-clo-fluxes-precipitation",
        "wb-clo-fluxes-runoff-irrigation",
        "wb-clo-fluxes-runoff-precipitation",
        "wb-clo-fluxes-runoff",
        "wb-clo-fluxes-soil-water-content",
        "wb-clo-soil-moisture",
        "wb-clo-unclosed-residual",
        "wb-core-fluxes-actual-evapotranspiration",
        "wb-core-fluxes-interception",
        "wb-core-fluxes-irrigation",
        "wb-core-fluxes-percolation",
        "wb-core-fluxes-precipitation",
        "wb-core-fluxes-runoff-irrigation",
        "wb-core-fluxes-runoff-precipitation",
        "wb-core-fluxes-runoff",
        "wb-core-fluxes-soil-water-content",
        "wb-core-lower-bucket-storage",
        "wb-core-post-constraint-storage-adjustment",
        "wb-core-soil-moisture",
        "wb-core-upper-bucket-storage",
    ],  
    "yield": [
        "dmp-above-cumulative",
        "dmp-above",
        "dmp-attainable-cumulative",
        "dmp-attainable",
        "dmp-cumulative",
        "dmp-days-since-last-visible-update",
        "dmp-relative-increase-above",
        "dry-matter-prod",
        "hi-dry-yield",
        "hi-fresh-yield",
        "hi-harvest-index-adjusted",
        "hi-harvest-index-leaf-sum",
        "hi-harvest-index-pol-adj",
        "hi-harvest-index-post-lower",
        "hi-harvest-index-post-upper",
        "hi-harvest-index-pre-anthesis-adj",
        "hi-harvest-index-reference",
        "hi-harvest-index-sto-sum",

    ],
    "vector-results": [], # field average geoparquet
}


#TODO maybe some of these variables can be only downloaded by category 
daily_preprocessed = {
    "crop-development":[
        "bare_topsoil_moisture",
        "effective_leaf_area_index",
        "fapar",
        "leaf_area_index",
        "surface_roughness",
        "topsoil_moisture",
        "vegetation_cover",
        "vegetation_height",
    ],
    "emissivity":[
        "emissivity"
    ],
    "hot-cold-pixels": [
        "cold_pixel_vegetation_mask",
        "hot_pixel_mask"
    ],
    "lst-terrain-correction": [
        "terrain_corrected_lst"
    ],
    "mask-consolidation": [
        "albedo",
        "b12",
        "manifest",
        "ndii",
        "ndre",
        "ndvi",
        "valid_mask",
        "vsdi",
        "water_mask",
    ],
    #TODO check seeds
    "seeding": [],
    # Same like mask consolidation
    "sentinel2-tile-features": [
        "albedo",
        "b12",
        "manifest",
        "ndii",
        "ndre",
        "ndvi",
        "pixel_class",
        "vsdi",
    ],
    #TODO download the whole category only 
    "solar-radiation": [],
    "spatial-mosaic": [
        "albedo",
        "b12",
        "ndii",
        "ndre",
        "ndvi",
        "valid_mask",
        "vsdi",
        "water_mask",
    ],
    "temporal-mosaic": [
        "albedo",
        "b12",
        "ndii",
        "ndre",
        "ndvi",
        "valid_mask",
        "vsdi",
        "water_mask",
    ],   
    # .zarr file    
    "thermal-cloud-mask": [],
    "thermal-sharpening": [
        "land_surface_temperature", # tif file 
    ],
    #.zarr file
    "vanzyl-surface-radiance": [],
    "viirs-surface-radiance": [ ],
    "weather": []
}

########################################################

MAPPINGS = {
    "static": static,
    "daily_science_outputs": daily_science_outputs,
    "daily_preprocessed": daily_preprocessed
}
_MAPPINGS = MAPPINGS

# category -> data_type, e.g. {"terrain": "static", "water-balance": "daily_science_outputs"}
_CATEGORY_TO_TYPE = {
    category: data_type
    for data_type, mapping in _MAPPINGS.items()
    for category in mapping
}

# variable -> data_type, e.g. {"slope": "static", "root-depth": "daily_science_outputs"}
_VARIABLE_TO_TYPE = {
    variable: data_type
    for data_type, mapping in MAPPINGS.items()
    for variables in mapping.values()
    for variable in variables
}


def get_data_type(name: str) -> str:
    """Return 'static' or 'daily_science_outputs' for a category or variable name."""
    if name in _CATEGORY_TO_TYPE:
        return _CATEGORY_TO_TYPE[name]
    if name in _VARIABLE_TO_TYPE:
        return _VARIABLE_TO_TYPE[name]
    raise KeyError(f"Unknown category or variable: {name!r}")