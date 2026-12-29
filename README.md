# Amy · Voice commands for an ESP32

“Turn on the light” has a short path through Amy. The speech recognizer returns text, a rule matches the verb and the target, and Python prepares an MQTT message. A phrase outside the rules takes a second path through a local language model.

**Team project · Python, Vosk, Ollama, Piper, MQTT and Wokwi**

![Architecture from our project presentation](images/architecture.webp)

## Try a command without a microphone

These checks use only the Python standard library.

```sh
python commands.py "Turn on the light"
python commands.py "deactivate the light"
python -m unittest -v
```

The first command prints `DRY RUN IoT_2ESI_VA/light turn_on`. The second checks an easy parsing mistake. The word “deactivate” contains “activate” but must turn the light off.

## How the voice path works

1. Vosk listens for **Amy** at 16 kHz. Wait for the spoken prompt, then give one command.
2. [The parser](commands.py) tries direct rules first. On an unmatched phrase, [the voice app](amy_voice_assistant.py) asks Gemma 3 1B through the local Ollama endpoint. Say **abort** during the cancellation window to skip the request.
3. The action and target must form an allowed pair. The app previews messages by default. Piper reads a response aloud.

| Target | Actions | Behavior in this version |
|---|---|---|
| Light | `turn_on`, `turn_off` | Preview or opt-in local MQTT |
| Music | `turn_on`, `turn_off` | Preview only |
| Door and garage | `open`, `close` | Preview only |

## Voice setup on Windows

Install Ollama, make sure its local server is running, and place the Vosk model directory `vosk-model-small-en-us-0.15` beside the script. In `piper/`, place `piper.exe`, its runtime files, `en_US-amy-medium.onnx` and the matching `.onnx.json` file.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull gemma3:1b
.\.venv\Scripts\python.exe amy_voice_assistant.py
```

## Inspect the light message

For the desktop demo, run a test MQTT broker on 127.0.0.1 port 1883, import [the Node-RED flow](demo/node-red.json) into a local Node-RED instance, deploy it and open Debug. Set `$env:AMY_LIGHT_MQTT="1"` before launching the voice app. A broker acknowledgement confirms message receipt only.

The optional [MicroPython example](demo/led.py) uses an external LED on GPIO23 through a series resistor to ground. It needs MicroPython with `umqtt.simple`, a board already connected to an isolated test network and a board-local `secrets.py` containing `LAB_BROKER`. The board must be able to reach a lab broker or bridge that receives the PC's light topic. A loopback-only broker is reachable only from the PC. Do not expose the demo broker to the internet or attach locks, doors or other real actuators.

## Scope

Our team demonstrated the architecture with a simulated ESP32 in Wokwi. This edition adapts our Windows Python application for public review. It adds offline tests, paired action validation, dry-run defaults and a light-only MQTT path. The small Node-RED monitor and GPIO23 receiver are new examples. The original Wokwi project, trained models and binaries are not bundled. Speech recognition can misunderstand intent, even when the resulting command is valid.

---

[Mohammed El Ouaghra](https://github.com/MOELOUAGHRA) · [Project page](https://moelouaghra.vercel.app/projects/amy/)
