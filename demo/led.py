"""Optional MicroPython receiver for an isolated lab with Wi-Fi already connected."""
from machine import Pin
from umqtt.simple import MQTTClient
from time import sleep
from secrets import LAB_BROKER

led = Pin(23, Pin.OUT, value=0)


def receive(topic, payload):
    if topic == b"IoT_2ESI_VA/light" and payload in (b"turn_on", b"turn_off"):
        led.value(int(payload == b"turn_on"))


client = MQTTClient(b"amy-lab-led", LAB_BROKER, port=1883, keepalive=0)
client.set_callback(receive)
while True:
    try:
        client.connect()
        client.subscribe(b"IoT_2ESI_VA/light")
        while True:
            client.wait_msg()
    except OSError:
        led.off()
        try:
            client.disconnect()
        except OSError:
            pass
        sleep(3)
