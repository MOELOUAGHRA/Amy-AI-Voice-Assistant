"""Rule-based command parsing, also usable with no audio packages installed."""
import re
import sys

ALLOWED = {
    "light": ("turn_on", "turn_off"),
    "music": ("turn_on", "turn_off"),
    "door": ("open", "close"),
    "garage": ("open", "close"),
}
BASE_TOPIC = "IoT_2ESI_VA"


def valid_result(data):
    if not isinstance(data, dict) or not isinstance(data.get("target"), str):
        return False
    return data.get("action") in ALLOWED.get(data["target"], ())


def message(data):
    if not valid_result(data):
        raise ValueError("Unsupported target/action pair")
    return BASE_TOPIC + "/" + data["target"], data["action"]


def fast_parser(text):

    text = " ".join(re.findall(r"[a-z']+", text.lower()))
    if re.search(r"\b(not|never|don't|dont|abort|cancel)\b", text):
        return {"target": "unknown", "action": "unknown"}
    if len(set(text.split()) & set(ALLOWED)) > 1:
        return {"target": "unknown", "action": "unknown"}

    # --------------------
    # GARAGE
    # --------------------

    if "garage" in text.split():

        if any(f" {x} " in f" {text} " for x in [
            "open",
            "access",
            "enter",
            "let me in",
            "allow me",
            "grant access",
            "give me access"
        ]):

            return {
                "action":"open",
                "target":"garage"
            }

        if any(f" {x} " in f" {text} " for x in [
            "close",
            "shut"
        ]):

            return {
                "action":"close",
                "target":"garage"
            }

    # --------------------
    # DOOR
    # --------------------

    if "door" in text.split():

        if any(f" {x} " in f" {text} " for x in [
            "open"
        ]):

            return {
                "action":"open",
                "target":"door"
            }

        if any(f" {x} " in f" {text} " for x in [
            "close",
            "shut"
        ]):

            return {
                "action":"close",
                "target":"door"
            }

    # --------------------
    # LIGHT
    # --------------------

    if "light" in text.split():
        if "deactivate" in text.split():
            return {"action": "turn_off", "target": "light"}

        if any(f" {x} " in f" {text} " for x in [
            "turn on",
            "switch on",
            "activate"
        ]):

            return {
                "action":"turn_on",
                "target":"light"
            }

        if any(f" {x} " in f" {text} " for x in [
            "turn off",
            "switch off",
            "deactivate"
        ]):

            return {
                "action":"turn_off",
                "target":"light"
            }

    # --------------------
    # MUSIC
    # --------------------

    if "music" in text.split():

        if any(f" {x} " in f" {text} " for x in [
            "play",
            "start",
            "turn on"
        ]):

            return {
                "action":"turn_on",
                "target":"music"
            }

        if any(f" {x} " in f" {text} " for x in [
            "stop",
            "pause",
            "turn off"
        ]):

            return {
                "action":"turn_off",
                "target":"music"
            }

    return None


if __name__ == "__main__":
    result = fast_parser(" ".join(sys.argv[1:]))
    if valid_result(result):
        print("DRY RUN", *message(result))
    elif result is None:
        print("No direct match. The voice app would ask the local language model.")
    else:
        print("Command ignored.")
