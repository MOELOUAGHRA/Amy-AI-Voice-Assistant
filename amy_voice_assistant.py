import os
import queue
import json
import requests
import sounddevice as sd
from vosk import Model, KaldiRecognizer
import subprocess
import winsound
import time
import paho.mqtt.client as mqtt
import random

from commands import fast_parser, valid_result, message


MODEL_PATH = "vosk-model-small-en-us-0.15"

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "gemma3:1b"

WAKE_WORD = "amy"
CANCEL_WORD = "abort"


def speak(text):

    subprocess.run(
        ["piper/piper.exe", "--model", "piper/en_US-amy-medium.onnx",
         "--output_file", "speech.wav"],
        input=(text + "\n").encode("utf-8"), check=True
    )
    winsound.PlaySound(
        "speech.wav",
        winsound.SND_FILENAME
    )


def startup_intro():

    winsound.Beep(523, 250)
    winsound.Beep(659, 250)
    winsound.Beep(784, 250)

    speak("Hello")
wake_responses = [
    "Yes?",
    "Listening",
    "I hear you",
    "How can I help",
    "I'm listening",
    "How may I assist",
    "I'm here",
    "What can I do for you",
    "Ready",
    "At your service"
]


def wake_beep():

    winsound.Beep(1200, 200)
    winsound.Beep(1500, 250)

# Default to a local preview. Only the demonstration light can be published.
mqtt_client = None


def send_mqtt(action, target):
    topic, payload = message({"action":action, "target":target})
    if mqtt_client is None or target != "light":
        print("DRY RUN", topic, payload)
        return False
    info = mqtt_client.publish(topic, payload, qos=1, retain=False)
    if info.rc != mqtt.MQTT_ERR_SUCCESS:
        print("Broker unavailable", info.rc)
        return False
    info.wait_for_publish(timeout=3)
    return info.is_published()


def listen_for_cancel():

    print("Say abort to cancel...")

    start = time.time()

    while time.time() - start < 2:

        data = q.get()

        if rec.AcceptWaveform(data):

            result = json.loads(rec.Result())

            text = result.get("text","").lower()

            print("HEARD:", text)

            if CANCEL_WORD in text:
                return True

    return False

# PROMPT
# ==========================================================

PROMPT = """
You are an IoT command parser.

Convert the user command into JSON.

Return ONLY JSON.

Allowed actions:
open
close
turn_on
turn_off
unknown

Allowed targets:
door
garage
light
music
unknown

Rules:

door -> open, close
garage -> open, close
light -> turn_on, turn_off
music -> turn_on, turn_off

let me in -> open
allow me in -> open
give me access -> open
grant access -> open

play -> turn_on
start -> turn_on
switch on -> turn_on

stop -> turn_off
pause -> turn_off
switch off -> turn_off

If the command does not clearly match a valid action and target:

{"action":"unknown","target":"unknown"}

Examples:

Open the door
{"action":"open","target":"door"}

Close the door
{"action":"close","target":"door"}

Open the garage
{"action":"open","target":"garage"}

Let me into the garage
{"action":"open","target":"garage"}

Give me access to the garage
{"action":"open","target":"garage"}

Turn on the light
{"action":"turn_on","target":"light"}

Turn off the light
{"action":"turn_off","target":"light"}

Play music
{"action":"turn_on","target":"music"}

Stop music
{"action":"turn_off","target":"music"}

What time is it
{"action":"unknown","target":"unknown"}

Tell me a joke
{"action":"unknown","target":"unknown"}

TARGET PRIORITY RULE:

The target is more important than the action.

If the action does not match the target,
convert the action to the closest valid action
for that target.

Examples:

Input: Open the music
Output: {"action":"turn_on","target":"music"}

Input: Close the music
Output: {"action":"turn_off","target":"music"}

Input: Open the light
Output: {"action":"turn_on","target":"light"}

Input: Close the light
Output: {"action":"turn_off","target":"light"}

Input: Turn on the garage
Output: {"action":"open","target":"garage"}

Input: Turn off the garage
Output: {"action":"close","target":"garage"}

Input: Turn on the door
Output: {"action":"open","target":"door"}

Input: Turn off the door
Output: {"action":"close","target":"door"}

Output JSON only.
"""


def ask_ai(command):

    for attempt in range(3):

        print(f"\nAI Attempt {attempt+1}/3")

        speak("Hmm. Thinking.")

        cancel = listen_for_cancel()

        if cancel:

            speak("Okay. Cancelled.")

            return {
                "action":"unknown",
                "target":"unknown"
            }

        prompt = PROMPT + f"""

Input: {command}

Output:
"""

        try:

            r = requests.post(
                OLLAMA_URL, timeout=25,
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0},
                    "format": "json"
                }
            )

            raw = r.json()["response"]

            print("RAW AI:")
            print(raw)

            data = json.loads(raw)

            if valid_result(data):

                action = data.get("action")
                target = data.get("target")

                if action and target:

                    return data

        except Exception as e:

            print("AI ERROR:", e)

    return {
        "action":"unknown",
        "target":"unknown"
    }


def execute(result):
    if not valid_result(result):
        speak("Sorry. I did not understand.")
        return
    action, target = result["action"], result["target"]
    try:
        acknowledged = send_mqtt(action, target)
    except (OSError, RuntimeError, ValueError) as exc:
        print("MQTT error:", exc)
        speak("Could not confirm the message.")
        return
    if acknowledged:
        speak("The broker received the light command.")
    elif target == "light" and mqtt_client is not None:
        speak("Could not confirm the message.")
    else:
        speak("Demo only. " + action.replace("_", " ") + " " + target)

# VOSK
# ==========================================================

q = queue.Queue()


def callback(indata, frames, time_info, status):

    q.put(bytes(indata))


def run():
    global rec, mqtt_client
    if os.getenv("AMY_LIGHT_MQTT") == "1":
        mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        mqtt_client.connect("127.0.0.1", 1883, 60)
        mqtt_client.loop_start()

    print("Loading Vosk...")

    model = Model(MODEL_PATH)

    rec = KaldiRecognizer(
        model,
        16000
    )

    startup_intro()

    print()
    print("READY")
    print("Say: Amy")

    listening_for_command = False

    with sd.RawInputStream(
        samplerate=16000,
        blocksize=8000,
        dtype="int16",
        channels=1,
        callback=callback
    ):

        while True:

            data = q.get()

            if rec.AcceptWaveform(data):

                result = json.loads(
                    rec.Result()
                )

                text = result.get(
                    "text",
                    ""
                ).lower()

                if not text:
                    continue

                print()
                print("YOU:", text)

                # ==================================================
                # WAKE WORD
                # ==================================================

                if not listening_for_command:

                    if WAKE_WORD in text.split():

                        wake_beep()

                        speak(random.choice(wake_responses))

                        listening_for_command = True

                        print("Listening for command...")

                else:

                    command = text

                    listening_for_command = False

                    print()
                    print("COMMAND:", command)

                    # ==================================================
                    # FAST PARSER FIRST
                    # ==================================================

                    parsed = fast_parser(command)

                    if parsed:

                        print()
                        print("FAST PARSER MATCH")
                        print(parsed)

                        execute(parsed)

                    else:

                        print()
                        print("NO RULE MATCH")
                        print("USING AI...")

                        ai_result = ask_ai(command)

                        print()
                        print("AI RESULT:")
                        print(ai_result)

                        execute(ai_result)


if __name__ == "__main__":
    run()
