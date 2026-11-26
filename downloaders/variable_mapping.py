# Set to True variables you want to download

static = {
    "aw3d30": {"aw3d30-v4.1": False},
    "crop-map": {"crop_map": False},
    "pedotransfer": {
        "bulk_density": False,
        "field_capacity": False,
        "saturated_hydraulic_conductivity": False,
        "saturation": False,
        "wilting_point": False
    },
    "soilgrids": {
        "clay_100-200": False,
        "clay_15-30": False,
        "phh2o_100-200": False,
        "sand_15-30": False,
        "soc_100-200": False,
        "soc_15-30": False
    },
    "temperature-amplitude": {"temperature_amplitude": False},
    "terrain": {
        "aspect": False,
        "slope": False,
    },
    "water-retention": {
        "residual_moisture": False,
        "saturation": False, # same as pedotransfer saturation
        "van_genuchten_inverse_alpha": False,
        "van_genuchten_n": False
    }
}

daily_science_outputs = {
    "atmosphere": {
        "actual-vapour-pressure-daily": False,
        "actual-vapour-pressure": False,
        "air-density-daily": False,
        "air-density": False,
        "air-pressure-daily": False,
        "air-pressure": False,
        "critical-soil-moisture": False,
        "extraterrestrial-radiation-daily": False,
        "extraterrestrial-radiation-horizontal": False,
        "growing-degree-days-cumulative": False,
        "growing-degree-days": False,
        "heat-stress-daily": False,
        "heat-stress": False,
        "leaf-resistance-estimate-daily": False,
        "leaf-resistance-estimate": False,
        "low-light-stress-daily": False,
        "low-light-stress": False,
        "psychrometric-constant-daily": False,
        "psychrometric-constant": False,
        "reference-evapotranspiration-daily": False,
        "saturation-pressure-slope-daily": False,
        "saturation-pressure-slope": False,
        "saturation-vapour-pressure-daily": False,
        "saturation-vapour-pressure": False,
        "sunset-hour-angle": False,
        "vapour-pressure-deficit-daily": False,
        "vapour-pressure-deficit": False,
        "vapour-stress-daily": False,
        "vapour-stress": False
        },
    "thermal-energy-balance": {
        "atmo-stab-aerodynamic-resistance": False,
        "atmo-stab-latent-heat": False,
        "atmo-stab-sensible-heat": False,
        "atmo-stab-temperature-difference-dt": False,
        "can-res-canopy-resistance-initial": False,
        "can-res-canopy-resistance": False,
        "en-part-evaporative-fraction": False,
        "en-part-ground-heat-inst": False,
        "en-part-latent-heat-canopy": False,
        "en-part-latent-heat-soil": False,
        "en-part-latent-heat": False,
        "en-part-sensible-heat-inst": False,
        "et-day-crop-coefficient": False,
        "et-day-evaporation-actual-daily": False,
        "et-day-evapotranspiration-actual-daily": False,
        "et-day-evapotranspiration-potential-daily": False,
        "et-day-transpiration-actual-daily": False,
        "et-day-transpiration-potential-daily": False,
        "g-inst-ground-heat-inst": False,
        "ghf-ground-heat-daily": False,
        "min-can-res-minimal-canopy-resistance": False,
        "net-rad-longwave-radiation-incoming": False,
        "net-rad-longwave-radiation-outgoing": False,
        "net-rad-net-radiation-canopy-instant": False,
        "net-rad-net-radiation-daily": False,
        "net-rad-net-radiation-instant": False,
        "net-rad-net-radiation-soil-instant": False,
        "pot-et-latent-heat-evaporation": False,
        "pot-et-latent-heat-potential-transpiration": False,
        "pot-et-potential-evaporative-fraction": False,
        "swp-moisture-stress": False,
        "swp-soil-moisture": False
    },
    "water-balance": {
        "applied-water": False,
        "et-rec-canopy-resistance": False,
        "et-rec-crop-coefficient-unstressed": False,
        "et-rec-crop-coefficient": False,
        "et-rec-daily-stress-factors-heat-stress": False,
        "et-rec-daily-stress-factors-leaf-resistance-estimate": False,
        "et-rec-daily-stress-factors-low-light-stress": False,
        "et-rec-daily-stress-factors-vapour-stress": False,
        "et-rec-evaporation-actual-daily": False,
        "et-rec-evaporation-potential-daily": False,
        "et-rec-evapotranspiration-deficit-daily": False,
        "et-rec-moisture-stress-coefficient": False,
        "et-rec-transpiration-actual-daily": False,
        "et-rec-transpiration-deficit-daily": False,
        "et-rec-transpiration-potential-daily": False,
        "evap-part-alpha-applied-water": False,
        "evap-part-evapotranspiration-due-to-precipitation-daily": False,
        "evapotranspiration-actual-daily": False,
        "evapotranspiration-applied-water": False,
        "evapotranspiration-potential-daily": False,
        "non-th-et-actual-evapotranspiration": False,
        "root-depth": False,
        "sm-rec-soil-moisture-reconciled": False,
        "wb-clo-fluxes-actual-evapotranspiration": False,
        "wb-clo-fluxes-interception": False,
        "wb-clo-fluxes-irrigation": False,
        "wb-clo-fluxes-percolation": False,
        "wb-clo-fluxes-precipitation": False,
        "wb-clo-fluxes-runoff-irrigation": False,
        "wb-clo-fluxes-runoff-precipitation": False,
        "wb-clo-fluxes-runoff": False,
        "wb-clo-fluxes-soil-water-content": False,
        "wb-clo-soil-moisture": False,
        "wb-clo-unclosed-residual": False,
        "wb-core-fluxes-actual-evapotranspiration": False,
        "wb-core-fluxes-interception": False,
        "wb-core-fluxes-irrigation": False,
        "wb-core-fluxes-percolation": False,
        "wb-core-fluxes-precipitation": False,
        "wb-core-fluxes-runoff-irrigation": False,
        "wb-core-fluxes-runoff-precipitation": False,
        "wb-core-fluxes-runoff": False,
        "wb-core-fluxes-soil-water-content": False,
        "wb-core-lower-bucket-storage": False,
        "wb-core-post-constraint-storage-adjustment": False,
        "wb-core-soil-moisture": False,
        "wb-core-upper-bucket-storage": False,

    },  
    "yield": {
        "dmp-above-cumulative": False,
        "dmp-above": False,
        "dmp-attainable-cumulative": False,
        "dmp-attainable": False,
        "dmp-cumulative": False,
        "dmp-days-since-last-visible-update": False,
        "dmp-relative-increase-above": False,
        "dry-matter-prod": False,
        "hi-dry-yield": False,
        "hi-fresh-yield": False,
        "hi-harvest-index-adjusted": False,
        "hi-harvest-index-leaf-sum": False,
        "hi-harvest-index-pol-adj": False,
        "hi-harvest-index-post-lower": False,
        "hi-harvest-index-post-upper": False,
        "hi-harvest-index-pre-anthesis-adj": False,
        "hi-harvest-index-reference": False,
        "hi-harvest-index-sto-sum": False,

    },
}


#TODO maybe some of these variables can be only downloaded by category 
daily_preprocessed = {
    "crop-development":{
        "bare_topsoil_moisture": False,
        "effective_leaf_area_index": False,
        "fapar": False,
        "leaf_area_index": True,
        "surface_roughness": False,
        "topsoil_moisture": False,
        "vegetation_cover": False,
        "vegetation_height": False,
    },
    "emissivity":{
        "emissivity": False
    },
    "hot-cold-pixels": {
        "cold_pixel_vegetation_mask": False,
        "hot_pixel_mask": False
    },
    "lst-terrain-correction": {
        "terrain_corrected_lst": False
    },
    "mask-consolidation": {
        "albedo": True,
        "b12": False,
        "manifest": False,
        "ndii": False,
        "ndre": False,
        "ndvi": False,
        "valid_mask": False,
        "vsdi": False,
        "water_mask": False,
    },
    #TODO check seeds
    "seeding": True,
    # Same like mask consolidation
    "sentinel2-tile-features": {
        "albedo": False,
        "b12": False,
        "manifest": False,
        "ndii": False,
        "ndre": False,
        "ndvi": False,
        "pixel_class": False,
        "vsdi": False,
    },
    #TODO download the whole category only 
    "solar-radiation": {       
    },
    "spatial-mosaic": {
        "albedo": False,
        "b12": False,
        "ndii": False,
        "ndre": False,
        "ndvi": False,
        "valid_mask": False,
        "vsdi": False,
        "water_mask": False,
    },
    "temporal-mosaic": {
        "albedo": False,
        "b12": False,
        "ndii": False,
        "ndre": False,
        "ndvi": False,
        "valid_mask": False,
        "vsdi": False,
        "water_mask": False,
    },   
    #TODO naming with tile_id     
    "thermal-cloud-mask": {
        "cloud_mask": False # zarr file 
    },
    #diagnostic folder with summary inside available 
    #TODO variable name with tile id
    "thermal-sharpening": {
        "land_surface_temperature": True # tif file 
    },
    #TODO variable name with tile id
    # manifest + diagnostic folder availble 
    "vanzyl-surface-radiance": {
        "surface_radiance": False # zarr file
    },
    "viirs-surface-radiance": {
        "surface_radiance": False # zarr file
    },
    #TODO download full category 
    # could have different generations 
    "weather": True
}

########################################################
def get_enabled_variables(category: str) -> list[str]:
    """Return the enabled variable names for a category."""
    if category not in _CATEGORY_TO_TYPE:
        raise KeyError(f"Unknown category: {category!r}")

    data_type = _CATEGORY_TO_TYPE[category]
    return [
        variable
        for variable, is_enabled in MAPPINGS[data_type][category].items()
        if is_enabled
    ]

def get_all_variables(category: str) -> list[str]:
    """Return all variable names for a category, regardless of enabled flag."""
    if category not in _CATEGORY_TO_TYPE:
        raise KeyError(f"Unknown category: {category!r}")

    return list(MAPPINGS[_CATEGORY_TO_TYPE[category]][category])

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
    if isinstance(variables, dict) #exclude boolean flags like "weather" (without variables)
    for variable in variables
}


def get_data_type(name: str) -> str:
    """Return 'static' or 'daily_science_outputs' for a category or variable name."""
    if name in _CATEGORY_TO_TYPE:
        return _CATEGORY_TO_TYPE[name]
    if name in _VARIABLE_TO_TYPE:
        return _VARIABLE_TO_TYPE[name]
    raise KeyError(f"Unknown category or variable: {name!r}")