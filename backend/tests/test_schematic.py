import unittest
from app.schematic import connect

class T(unittest.TestCase):
    def test_wire_path_connects_labels(self):
        labels = [{"text": "L1", "box": [0, 0, 20, 10]}, {"text": "T1", "box": [200, 0, 220, 10]}, {"text": "C", "box": [0, 300, 20, 310]}]
        segs = [(20, 5, 100, 5), (102, 5, 200, 5)]
        self.assertEqual(connect(labels, segs), [("L1", "T1")])
    def test_unconnected(self):
        self.assertEqual(connect([{"text": "A", "box": [0, 0, 5, 5]}], [(100, 100, 150, 100)]), [])

class R(unittest.TestCase):
    def test_chart_region(self):
        try:
            import cv2, numpy as np
        except ImportError:
            self.skipTest("opencv not installed")
        from app.regions import chart_regions
        img = np.full((800, 600), 255, "uint8"); cv2.rectangle(img, (60, 100), (540, 400), 0, 3); cv2.line(img, (60, 250), (540, 250), 0, 3)
        ok, png = cv2.imencode(".png", img)
        self.assertEqual(len(chart_regions(png.tobytes())), 1)

if __name__ == "__main__": unittest.main()
