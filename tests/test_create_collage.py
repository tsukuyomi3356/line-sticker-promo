#!/usr/bin/env python3
"""Offline image grid tests with generated solid-color placeholders ONLY.
Never use these placeholders for real SNS promotional images.
"""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from create_collage import collage
from PIL import Image
class TestCollage(unittest.TestCase):
    def test_grid_dimensions_8_16_24(self):
        for n in (8,16,24):
            with self.subTest(n=n):
                images=[Image.new("RGBA",(370,320),(i%255,30,90,255)) for i in range(n)]
                sheet=collage(images)
                self.assertEqual(sheet.size,(1600,n//4*350))
    def test_invalid_image_counts(self):
        with self.assertRaises(ValueError):
            collage([Image.new("RGBA",(370,320))]*9)
if __name__=="__main__":unittest.main()
