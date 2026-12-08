import unittest
from app.fusion import rrf
from app.pii import redact
from app.chunking import chunks, chunk_segments
from app.util import parse_data_url, fmt_ts
from app.bms import analyze, sat_temp

class T(unittest.TestCase):
    def test_rrf_prefers_consensus(self):
        r = rrf([["a", "b", "c"], ["b", "a", "d"], ["b", "x"]])
        self.assertEqual(r[0][0], "b")
    def test_redact(self):
        s = redact("Call me at (555) 123-4567 or joe@example.com, I'm at 123 Main Street.")
        self.assertNotIn("555", s); self.assertNotIn("joe@", s); self.assertIn("[ADDRESS]", s)
    def test_chunks(self):
        c = chunks("word " * 1000, 900, 100)
        self.assertTrue(all(len(x) <= 900 for x in c)); self.assertGreater(len(c), 4)
    def test_segments(self):
        segs = [{"start": i * 5.0, "end": i * 5.0 + 5, "text": f"s{i}"} for i in range(30)]
        out = chunk_segments(segs)
        self.assertEqual(out[0]["t0"], 0.0); self.assertEqual(out[1]["t0"], 35.0); self.assertGreaterEqual(out[-1]["t1"], 149.0)
    def test_data_url(self):
        self.assertIsNone(parse_data_url("data:text/html;base64,AAAA"))
        self.assertEqual(parse_data_url("data:image/png;base64,AAAA")[0], "image/png"); self.assertEqual(fmt_ts(194), "03:14")
    def test_bms(self):
        self.assertEqual(round(sat_temp(118)), 40)
        j = analyze([{"suction_psig": 118, "suction_temp_f": 50, "discharge_psig": 317, "liquid_temp_f": 90}])
        self.assertEqual(round(j["superheat"]["avg"]), 10); self.assertEqual(round(j["subcooling"]["avg"]), 10)

if __name__ == "__main__": unittest.main()
