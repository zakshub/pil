import json
import unittest
from unittest.mock import Mock, patch

from pil_link import phone_client


class PhoneClientTests(unittest.TestCase):
    @patch("pil_link.phone_client.urlopen")
    def test_fetch_events_uses_phone_target_and_cursor(self, mock_urlopen):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = json.dumps({"events": [{"id": 4}]}).encode()
        mock_urlopen.return_value = response

        events = phone_client.fetch_events("http://127.0.0.1:8766/", "secret", 3)

        self.assertEqual(events, [{"id": 4}])
        request = mock_urlopen.call_args.args[0]
        self.assertIn("target=phone", request.full_url)
        self.assertIn("after=3", request.full_url)
        self.assertIn("token=secret", request.full_url)

    @patch("pil_link.phone_client.subprocess.run")
    def test_vibrate_calls_termux_api(self, mock_run):
        phone_client.vibrate(250)
        mock_run.assert_called_once_with(
            ["termux-vibrate", "-d", "250"],
            check=True,
            stdout=phone_client.subprocess.DEVNULL,
        )


if __name__ == "__main__":
    unittest.main()
