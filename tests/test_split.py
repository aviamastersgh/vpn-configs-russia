import base64, json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import split  # noqa: E402


def vmess(name):
    return "vmess://" + base64.b64encode(json.dumps({"add": "1.1.1.1", "port": 443, "id": "x", "ps": name}).encode()).decode()


class Split(unittest.TestCase):
    def test_protocols_and_repeats(self):
        got = split.sort(["vless://a@1.1.1.1:443?security=reality#A\n# note\n" + vmess("one"), "vless://a@1.1.1.1:443?security=reality#B\n" + vmess("two") + "\nhy2://p@2.2.2.2:443\nss://x@3.3.3.3:1\ntuic://z"])
        self.assertEqual({k: len(v) for k, v in got.items() if v}, {"vless-reality": 1, "vmess": 1, "hysteria2": 1, "shadowsocks": 1})
        self.assertTrue(got["vless-reality"][0].endswith("#A"))

    def test_unprotected_and_broken_are_skipped(self):
        self.assertFalse(any(split.sort(["vless://a@1.1.1.1:80?security=none\nvless://[bad\njavascript://x\n"]).values()))


if __name__ == "__main__":
    unittest.main()
