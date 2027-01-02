import unittest
from pathlib import PurePosixPath
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cook_terrain import source_model_path
class TerrainWirePath(unittest.TestCase):
 def test_portable_manifest_key(self):
  # The Git manifest has POSIX logical paths on every executor.
  self.assertEqual(source_model_path('district/terrain.glb.gz?v=test'),'imports/district/terrain.glb.gz')
