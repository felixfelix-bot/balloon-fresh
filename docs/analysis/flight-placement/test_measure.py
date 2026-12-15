import unittest
import pcbnew
from measure import classification, polygon_set

class MeasurementTests(unittest.TestCase):
    def test_safety_functions_stay(self):
        for ref in ['C_CAP1','C_CAP2','U_CUT1','U1','U2','U3','J_W1','H1','C10']:
            self.assertEqual(classification(ref),'keep')
    def test_only_legacy_radio_sites_removed(self):
        for ref in ['U_C','U_E28']:
            self.assertEqual(classification(ref),'remove')
        self.assertEqual(classification('J_PROG'),'optional')
    def test_polygon_area_not_bbox(self):
        ps=pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
        for x,y in [(0,0),(2,0),(2,1),(1,1),(1,2),(0,2)]: ps.Append(x*1000000,y*1000000)
        self.assertEqual(polygon_set(ps).area,3)
    def test_empty_courtyard_is_not_fabricated(self):
        self.assertTrue(polygon_set(pcbnew.SHAPE_POLY_SET()).is_empty)

if __name__=='__main__': unittest.main()
