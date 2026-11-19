"""Shared perspective spacing, stroke weight and stable host bindings."""
import unittest
from generate import Scene,IDS,PROPERTIES
from myj_projection import ADJACENT_CONTACT_Y
from road_projection_cache import (ROWS,SAMPLE_DEFAULTS,sample_name,projected_dash_x,
    dash_stroke_expression,dash_opacity_expression,dash_y,DASH_CYCLES,DASH_RATIO,
    PERSPECTIVE_EXPONENT,Y_TOP,Y_BOTTOM,LANE_WIDTH_TOP,LANE_WIDTH_BOTTOM,
    INNER_STROKE,OUTER_STROKE,boundary_x,stroke_width)


class RoadProjectionCacheTest(unittest.TestCase):
    def test_straight_boundaries_use_three_equal_lanes(self):
        self.assertAlmostEqual(LANE_WIDTH_TOP/800,.108)
        self.assertAlmostEqual(LANE_WIDTH_BOTTOM/800,.207)
        self.assertAlmostEqual(Y_TOP/480,.18)
        self.assertAlmostEqual(Y_BOTTOM/480,.83)
        for lane in (-1.5,-.5,.5,1.5):
            for t in (0,.25,.5,.75,1):
                y=Y_TOP+(Y_BOTTOM-Y_TOP)*t
                x=eval(projected_dash_x(lane),{'__builtins__':{}},dict(input=y))
                self.assertAlmostEqual(x,boundary_x(lane,y))
                width=LANE_WIDTH_TOP+(LANE_WIDTH_BOTTOM-LANE_WIDTH_TOP)*t
                self.assertAlmostEqual(x,400+lane*width)
                self.assertAlmostEqual(x+boundary_x(-lane,y),800)
                self.assertTrue(0<x<800)
        self.assertGreater(Y_BOTTOM,ADJACENT_CONTACT_Y)
        self.assertAlmostEqual(ADJACENT_CONTACT_Y/480,.75)

    def test_perspective_loop_foreshortens_dashes_and_wraps(self):
        self.assertEqual((DASH_CYCLES,DASH_RATIO,PERSPECTIVE_EXPONENT),(8,.44,1.45))
        self.assertEqual(dash_y(1,0),Y_TOP)
        for row in range(ROWS-1):
            for end in (0,1):
                self.assertAlmostEqual(dash_y(row,end,1),dash_y(row+1,end,0))
        span=Y_BOTTOM-Y_TOP
        for i in range(DASH_CYCLES):
            for end in (0,1):
                self.assertAlmostEqual(dash_y(i+1,end),Y_TOP+span*((i+end*.44)/7.44)**1.45)
        self.assertGreater(dash_y(8,1)-dash_y(8,0),dash_y(1,1)-dash_y(1,0))
        # The last dash advances, clips at the bottom, and clears it before wrap.
        self.assertGreater(dash_y(8,0,.25),dash_y(8,0,0))
        self.assertLess(dash_y(8,0,.25),Y_BOTTOM)
        self.assertEqual(dash_y(8,1,.25),Y_BOTTOM)
        self.assertEqual(dash_y(8,0,1),Y_BOTTOM)
        self.assertEqual(dash_y(8,1,1),Y_BOTTOM)

    def test_stroke_weight_follows_depth_and_clipped_dashes_are_hidden(self):
        for weights,expected in ((INNER_STROKE,(4,16)),(OUTER_STROKE,(4,12))):
            for y,pixels in zip((Y_TOP,Y_BOTTOM),expected):
                self.assertAlmostEqual(stroke_width(y,weights)*2.25,pixels)
            far,near=300,360
            values={'input':near,sample_name(0,0):far}
            self.assertAlmostEqual(eval(dash_stroke_expression(0,weights),{'__builtins__':{}},values),
                                   stroke_width((near+far)/2,weights))
        def opacity(far,near):
            return eval(dash_opacity_expression(0),{'__builtins__':{}},
                        {'input':near,sample_name(0,0):far,'min':min,'max':max})
        self.assertEqual(opacity(Y_TOP,Y_TOP),0)
        self.assertEqual(opacity(Y_BOTTOM,Y_BOTTOM),0)
        self.assertEqual(opacity(350,370),1)
        self.assertEqual(opacity(350,Y_BOTTOM),1)

    def test_samples_are_shared_and_telemetry_ids_remain_stable(self):
        doc=Scene().build()
        road=doc.find("Artboard[@name='Road motion']")
        nodes=[n for n in road.findall('Node') if n.get('name','').startswith('Shared road sample')]
        self.assertEqual(len(nodes),2*ROWS)
        self.assertEqual(len(SAMPLE_DEFAULTS),2*ROWS)
        for name,value in SAMPLE_DEFAULTS.items():
            self.assertEqual(PROPERTIES[name],('Number',value))
            self.assertTrue(IDS[name].startswith('9:'))
        self.assertEqual(len(set(IDS.values())),len(IDS))
        self.assertNotIn('1:100',IDS.values())
        for node in nodes:
            publications=[b for b in node.findall('DataBindContext') if b.get('direction')=='true']
            self.assertEqual(len(publications),1)
        projection=[f for f in doc.findall('DataConverterFormula')
                    if f.get('name','').startswith(('Projected inner boundary','_laneSample'))]
        self.assertLess(sum(len(list(f.iter())) for f in projection),25000)


if __name__=='__main__':
    unittest.main()
