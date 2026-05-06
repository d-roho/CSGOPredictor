"""Imports"""
import logging

import config
import exceptions

logger = logging.getLogger(__name__)


def exception_handler(snapshot):
    if snapshot.get("allplayers") is None:
        raise exceptions.MatchNotStarted
    if snapshot.get("map", {}).get("phase") == "warmup":
        raise exceptions.WarmUp
    if len(snapshot["allplayers"]) == 0:
        raise exceptions.EmptyServer
    return snapshot


def snapshot_formatter(ssoriginal):
    """Rename player keys to player1…playerN for deterministic dict access."""
    ss = ssoriginal
    player_names = list(ss["allplayers"].keys())
    for i, name in enumerate(player_names):
        ss["allplayers"][f"player{i + 1}"] = ss["allplayers"].pop(name)
    return ss


def snapshot_arrayfier(snapshot_formatted):
    """Build the 24-element feature vector expected by the trained model.

    Attribute order:
      0  map
      1  bomb_planted
      2  ct_score
      3  t_score
      4  time_left
      5  ct_players_alive
      6  t_players_alive
      7  ct_health
      8  t_health
      9  ct_armor
      10 t_armor
      11 ct_pistols_special
      12 t_pistols_special
      13 t_pistols_standard
      14 ct_pistols_standard
      15 ct_primaries_force
      16 t_primaries_force
      17 ct_primaries_fullbuy
      18 t_primaries_fullbuy
      19 ct_grenades
      20 t_grenades
      21 ct_helmets
      22 t_helmets
      23 ct_defuse_kits  (not transmitted by GSI — always 0)
    """
    snap = snapshot_formatted
    predictors = [0] * 24

    # --- var 0: map ---
    map_string = snap["map"]["name"]
    predictors[0] = config.MAP_CODES.get(map_string, config.DEFAULT_MAP_CODE)
    if map_string not in config.MAP_CODES:
        logger.debug("Unknown map '%s' — defaulting to code %d", map_string, config.DEFAULT_MAP_CODE)

    # --- var 1: bomb planted ---
    if "bomb" in snap.get("round", {}).keys():
        predictors[1] = 1

    # --- vars 2, 3: scores ---
    predictors[2] = snap["map"]["team_ct"]["score"]
    predictors[3] = snap["map"]["team_t"]["score"]

    # --- var 4: time left ---
    try:
        predictors[4] = int(float(snap["phase_countdowns"]["phase_ends_in"]))
    except (KeyError, TypeError, ValueError):
        predictors[4] = 0

    # --- vars 5-22: single pass over all players ---
    ct_alive = ct_health = ct_armor = ct_helmets = 0
    t_alive = t_health = t_armor = t_helmets = 0
    ct_pistols_special = ct_pistols_standard = 0
    ct_primaries_force = ct_primaries_fullbuy = ct_grenades = 0
    t_pistols_special = t_pistols_standard = 0
    t_primaries_force = t_primaries_fullbuy = t_grenades = 0

    players = snap["allplayers"]
    for i in range(len(players)):
        player = players[f"player{i + 1}"]
        state = player.get("state", {})
        team = player.get("team", "")
        health = state.get("health", 0)
        is_ct = team == "CT"
        is_t = team == "T"

        if health > 0:
            if is_ct:
                ct_alive += 1
                ct_health += health
            elif is_t:
                t_alive += 1
                t_health += health

        armor = state.get("armor", 0)
        if armor > 0:
            if is_ct:
                ct_armor += armor
            elif is_t:
                t_armor += armor

        if state.get("helmet") is True:
            if is_ct:
                ct_helmets += 1
            elif is_t:
                t_helmets += 1

        weapons = player.get("weapons", {})
        for slot_idx in range(len(weapons)):
            weapon_name = weapons.get(f"weapon_{slot_idx}", {}).get("name", "")
            if weapon_name in config.WEAPONS_IGNORE:
                continue
            if weapon_name in config.PISTOLS_SPECIAL:
                if is_ct:
                    ct_pistols_special += 1
                elif is_t:
                    t_pistols_special += 1
            elif weapon_name in config.PISTOLS_STANDARD:
                if is_ct:
                    ct_pistols_standard += 1
                elif is_t:
                    t_pistols_standard += 1
            elif weapon_name in config.PRIMARIES_FORCE:
                if is_ct:
                    ct_primaries_force += 1
                elif is_t:
                    t_primaries_force += 1
            elif weapon_name in config.PRIMARIES_FULLBUY:
                if is_ct:
                    ct_primaries_fullbuy += 1
                elif is_t:
                    t_primaries_fullbuy += 1
            elif weapon_name in config.GRENADES:
                if is_ct:
                    ct_grenades += 1
                elif is_t:
                    t_grenades += 1

    predictors[5]  = ct_alive
    predictors[6]  = t_alive
    predictors[7]  = ct_health
    predictors[8]  = t_health
    predictors[9]  = ct_armor
    predictors[10] = t_armor
    predictors[11] = ct_pistols_special
    predictors[12] = t_pistols_special
    predictors[13] = t_pistols_standard
    predictors[14] = ct_pistols_standard
    predictors[15] = ct_primaries_force
    predictors[16] = t_primaries_force
    predictors[17] = ct_primaries_fullbuy
    predictors[18] = t_primaries_fullbuy
    predictors[19] = ct_grenades
    predictors[20] = t_grenades
    predictors[21] = ct_helmets
    predictors[22] = t_helmets
    # predictors[23] = ct_defuse_kits  (not transmitted via GSI)

    return predictors
