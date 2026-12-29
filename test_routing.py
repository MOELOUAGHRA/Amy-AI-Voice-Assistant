"""Test the lab routing rules with stubbed Windows and audio dependencies."""
import sys
import unittest
from unittest.mock import MagicMock, patch

modules = ("requests", "sounddevice", "vosk", "winsound", "paho", "paho.mqtt",
           "paho.mqtt.client")
with patch.dict(sys.modules, {name: MagicMock() for name in modules}):
    import amy_voice_assistant as amy


class TestRouting(unittest.TestCase):
    def test_preview_is_default(self):
        self.assertIsNone(amy.mqtt_client)
        self.assertFalse(amy.send_mqtt("turn_on", "light"))

    def test_light_only(self):
        broker = MagicMock()
        with patch.object(amy, "mqtt_client", broker):
            for action, target in [("open", "door"), ("open", "garage"), ("turn_on", "music")]:
                self.assertFalse(amy.send_mqtt(action, target))
            broker.publish.assert_not_called()
            broker.publish.return_value.rc = amy.mqtt.MQTT_ERR_SUCCESS
            broker.publish.return_value.is_published.return_value = True
            self.assertTrue(amy.send_mqtt("turn_on", "light"))
            broker.publish.assert_called_once_with("IoT_2ESI_VA/light", "turn_on",
                                                   qos=1, retain=False)
