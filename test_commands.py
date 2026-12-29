import unittest
from commands import fast_parser, valid_result, message


class Commands(unittest.TestCase):
    def test_direct_commands(self):
        for text, target, action in [
            ("open the garage","garage","open"),("shut garage","garage","close"),
            ("Open the door!","door","open"),("close door","door","close"),
            ("play music","music","turn_on"),("pause music","music","turn_off"),
            ("activate light","light","turn_on"),("deactivate light","light","turn_off"),
            ("switch on the light","light","turn_on")]:
            with self.subTest(command=text):
                self.assertEqual(message(fast_parser(text)),("IoT_2ESI_VA/"+target,action))

    def test_unrecognized(self):
        self.assertIsNone(fast_parser("how warm is it"))
        self.assertIsNone(fast_parser("play the musical"))

    def test_rejected(self):
        for text in ["do not open the door", "never activate light",
                     "turn on light and open garage", "don't play music"]:
            self.assertFalse(valid_result(fast_parser(text)))

    def test_malformed_model_response(self):
        for response in [None, {}, {"action":"open","target":"light"},
                         {"action":"close","target":[]},{"target":"unknown"}]:
            with self.assertRaises(ValueError):
                message(response)
