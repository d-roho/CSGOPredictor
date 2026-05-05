"""Central configuration for CSGOPredictor. Edit these values to customize behavior."""

# GSI server settings
GSI_HOST = "localhost"
GSI_PORT = 3000
GSI_AUTH_TOKEN = "odM6BOq8stAsOpRJK4hb"

# Prediction thresholds
FREEZETIME_DEFAULT_SECONDS = 115  # time_left substituted during freeze so it doesn't skew T-side
BOMB_NEAR_EXPIRY_SECONDS = 5.0    # below this, treat bomb as virtual T win

# Map encoding used during model training.
# de_ancient (added to pool 2021) was not in the training set; it gets its own
# code (8) so it no longer collides with de_nuke (4).  Predictions on de_ancient
# will be less reliable than on maps the model was trained on.
MAP_CODES = {
    "de_cache":    0,
    "de_dust2":    1,
    "de_inferno":  2,
    "de_mirage":   3,
    "de_nuke":     4,
    "de_overpass": 5,
    "de_train":    6,
    "de_vertigo":  7,
    "de_ancient":  8,
}
DEFAULT_MAP_CODE = 1  # falls back to de_dust2 for unknown maps

# Weapon classification lists (must match training data)
PISTOLS_SPECIAL = frozenset([
    "weapon_cz75auto", "weapon_elite", "weapon_r8revolver",
    "weapon_deagle", "weapon_fiveseven", "weapon_p250", "weapon_tec9",
])
PISTOLS_STANDARD = frozenset([
    "weapon_usps", "weapon_glock", "weapon_hkp2000",
])
PRIMARIES_FORCE = frozenset([
    "weapon_bizon", "weapon_famas", "weapon_galilar", "weapon_mac10",
    "weapon_mag7", "weapon_mp5sd", "weapon_mp7", "weapon_mp9",
    "weapon_negev", "weapon_nova", "weapon_p90", "weapon_sawedoff",
    "weapon_ssg08", "weapon_ump45", "weapon_xm1014",
])
PRIMARIES_FULLBUY = frozenset([
    "weapon_ak47", "weapon_aug", "weapon_awp", "weapon_g3sg1",
    "weapon_m249", "weapon_m4a1s", "weapon_m4a1", "weapon_m4a1_silencer",
    "weapon_m4a4", "weapon_scar20", "weapon_sg556",
])
GRENADES = frozenset([
    "weapon_hegrenade", "weapon_frag_grenade", "weapon_flashbang",
    "weapon_smokegrenade", "weapon_decoy", "weapon_molotov", "weapon_incgrenade",
])
WEAPONS_IGNORE = frozenset([
    "weapon_knife", "weapon_knife_t", "weapon_c4",
])
