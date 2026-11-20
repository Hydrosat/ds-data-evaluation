IW_MATCHES = {
    "evapotranspiration_actual": "actual_evapotranspiration",
    "evaporation_actual": "actual_evaporation",
    "evapotranspiration_potential": "potential_evapotranspiration",
    "ndvi": "ndvi",
    "vegetation_cover": "vegetation_cover",
    "precipitation": "precipitation",
    "applied_water": "applied_water",
    "soil_moisture": "soil_moisture_root_zone_today",
}

# Exact sensor column prefix. Sensor identifiers can follow the unit.
SENSOR_MATCHES = {
    "evapotranspiration_actual": "Actual Evapotranspiration [mm]",
    "soil_moisture": "Soil Moisture [cm3/cm3]",
    "applied_water": "Applied Water [mm]",
    "dry_matter_production": "Dry Matter [kg/ha]",
}

# Variables that should be reviewed before numeric comparison.
# They are still plotted, but comparisons are disabled by default.
REVIEW_VARIABLES = {
    "soil_moisture",
    "dry_matter_production",
}

# Known daily fluxes; cumulative comparison panel will be included.
CUMULATIVE_VARIABLES = {
    "evapotranspiration_actual",
    "evaporation_actual",
    "precipitation",
    "applied_water",
}

# HyWater numeric columns that are metadata rather than variables
EXCLUDE = {
    "field_id",
    "external_field_id",
    "season_tile_id",
    "tile_id",
}


BACKGROUND = "#F8FAFC"
PANEL_BACKGROUND = "#FFFFFF"
TEXT_DARK = "#172033"
TEXT_LIGHT = "#64748B"
GRID_COLOR = "#DCE3EC"

COLORS = {
    "HyWater": "#2463EB",
    "IrriWatch": "#16A085",
    "Sensor": "#F97316",
}

UNITS = {
    "evapotranspiration_actual": "mm",
    "evaporation_actual": "mm",
    "evapotranspiration_potential": "mm",
    "precipitation": "mm/day",
    "applied_water": "mm/day",
    "soil_moisture": "cm³/cm³",
    "ndvi": "-",
    "vegetation_cover": "-",
}

DPI = 200

DMP_EXCLUDED_FIELDS = {"06087095175"}

FIELDS = [
    ("evapotranspiration_actual", "Actual Evapotranspiration [mm] 19325095482_IOE-01288"),
    ("evapotranspiration_actual", "Actual Evapotranspiration [mm] 06087095749_IOE-01283"),
    ("evapotranspiration_actual", "Actual Evapotranspiration [mm] 06087095175_IOE-01287"),
    ("evapotranspiration_actual", "Actual Evapotranspiration [mm] 06087092173-2_IOE-01282"),
    ("evapotranspiration_actual", "Actual Evapotranspiration [mm] 06087092280_IOE-01289"),
    ("vegetation_height", "Height [m]"),
    ("dry_matter_production", "Dry Matter [kg/ha]"),
    ("fresh_yield", "Yield [kg/ha]"),
    ("applied_water", "Applied Water [mm]")
    
]

DAILY_ACCURACY_VARIABLES = {
    "vegetation_height",
    "leaf_area_index"
}