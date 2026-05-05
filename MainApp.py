#  -*- coding: utf-8 -*-
"""
@author: d-roho
"""
import logging
import sys
import time

import config
from gsi_pinger import pingerfunc

# ---------------------------------------------------------------------------
# Logging setup — INFO to console, DEBUG available via -v flag
# ---------------------------------------------------------------------------
_log_level = logging.DEBUG if "-v" in sys.argv else logging.INFO
logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    level=_log_level,
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Windows-only imports (pause-and-play feature)
# ---------------------------------------------------------------------------
try:
    import pywintypes
    from win32gui import GetWindowText, GetForegroundWindow
    _WIN32_AVAILABLE = True
except ImportError:
    _WIN32_AVAILABLE = False
    logger.warning(
        "pywin32 not available — pause-and-play detection disabled on this platform."
    )


def current_window():
    if not _WIN32_AVAILABLE:
        return ""
    return GetWindowText(GetForegroundWindow())


def welcome_message():
    if "-w" not in sys.argv:
        try:
            with open("welcome.txt", "r") as f:
                print("".join(f))
        except OSError:
            pass
        print("CSGOPredictor Launched Successfully!")
        print("PAUSE-AND-PLAY =", "DISABLED" if "-p" in sys.argv else "ENABLED")
        if "delay" in sys.argv:
            delay_index = sys.argv.index("delay") + 1
            delay_value = float(sys.argv[delay_index])
            print(f"DELAY VALUE = {delay_value} seconds")
        else:
            print("DELAY VALUE = 0 seconds")
        time.sleep(1.5)


def change_dir():
    import os
    dir_path = os.path.dirname(os.path.realpath(__file__))
    os.chdir(str(dir_path))
    logger.info("Working directory: %s", dir_path)
    return dir_path


def import_model():
    import sklearn_json as skljson
    logger.info("Importing model...")
    model = skljson.from_json("CSGOPredictor")
    logger.info("Model imported successfully.")
    return model


def _wait_for_snapshot():
    """Block until pingerfunc returns a non-empty dict."""
    result = {}
    while not result:
        result = pingerfunc()
    return result


def check_for_match_start():
    logger.info("Waiting for CS:GO to be launched...")
    test = _wait_for_snapshot()
    logger.info("CS:GO has been launched!")
    logger.info("Waiting for match to begin...")
    while test.get("allplayers") is None:
        test = pingerfunc()
    while test.get("map", {}).get("phase") == "warmup":
        test = pingerfunc()
    logger.info("Match has begun!")


def match_start_check_postlaunch():
    """Wait until a live (non-warmup, non-empty) match snapshot arrives."""
    while True:
        try:
            test = pingerfunc()
            players = test.get("allplayers") if test else None
            if players and len(players) > 0:
                if test.get("map", {}).get("phase") != "warmup":
                    return
            time.sleep(1)
        except Exception:
            logger.debug("match_start_check_postlaunch: transient error, retrying", exc_info=True)
            time.sleep(1)


def parse_and_predict():
    window = current_window()
    welcome_message()
    change_dir()
    model = import_model()
    check_for_match_start()

    from snapshot_parser import exception_handler, snapshot_formatter, snapshot_arrayfier
    import exceptions
    from listener import pause_detector, pause_screen

    pause_counter = 0
    delay_req = "delay" in sys.argv
    delay_value = 0.0
    if delay_req:
        delay_index = sys.argv.index("delay") + 1
        delay_value = float(sys.argv[delay_index])

    while True:
        try:
            if delay_req:
                time.sleep(delay_value)

            # Check for pause request from previous loop iteration
            if "-p" not in sys.argv:
                from listener import raise_pause_screen
                if raise_pause_screen:
                    pause_screen()

            # Ping for latest snapshot
            snapshot = None
            while snapshot is None:
                snapshot = pingerfunc()

            snapshot = exception_handler(snapshot)
            snapshot_formatted = snapshot_formatter(snapshot)
            predictors = snapshot_arrayfier(snapshot_formatted)

            # During freezetime substitute a neutral time value so low
            # time_left doesn't bias predictions toward T-side.
            if snapshot_formatted["phase_countdowns"].get("phase") == "freezetime":
                predictors[4] = config.FREEZETIME_DEFAULT_SECONDS

            pred_nested = model.predict_proba([predictors])
            pred = [round(p * 100, 2) for p in pred_nested[0]]

            # Override with deterministic outcomes when the round winner is known.
            round_data = snapshot_formatted.get("round", {})
            if round_data.get("phase") == "over":
                if round_data.get("win_team") == "T":
                    pred = [0, 100]
                elif round_data.get("win_team") == "CT":
                    pred = [100, 0]

            # Bomb about to explode — T-side virtual win.
            countdown = snapshot_formatted.get("phase_countdowns", {})
            if countdown.get("phase") == "bomb":
                try:
                    if float(countdown.get("phase_ends_in", 999)) < config.BOMB_NEAR_EXPIRY_SECONDS:
                        pred = [0, 100]
                except (TypeError, ValueError):
                    pass

            logger.info("Prediction: CT=%.2f%%  T=%.2f%%", pred[0], pred[1])
            with open("predictions.txt", "a") as fh:
                fh.write(str(pred) + "\n")

            # Poll for pause request (every 10 loops, or every loop when delayed)
            if "-p" not in sys.argv and _WIN32_AVAILABLE:
                if current_window() == window:
                    if delay_req or pause_counter % 10 == 0:
                        pause_detector()
            pause_counter += 1

        except exceptions.EmptyServer:
            logger.warning("Server is empty — waiting for a player to join...")
            time.sleep(1)
            match_start_check_postlaunch()
            logger.info("Player(s) detected!")
            time.sleep(1)

        except exceptions.MatchNotStarted:
            logger.warning("Not spectating a match — waiting...")
            time.sleep(1)
            match_start_check_postlaunch()
            logger.info("Match has begun!")
            time.sleep(1)

        except exceptions.WarmUp:
            logger.info("Match is in warm-up — predictions will begin after warm-up.")
            time.sleep(1)
            check_for_match_start()
            time.sleep(1)

        except KeyError:
            logger.warning("KeyError in main loop — restarting. Please report on GitHub if frequent.")
            time.sleep(5)

        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received — exiting.")
            time.sleep(0.5)
            sys.exit(0)


if __name__ == "__main__":
    parse_and_predict()
