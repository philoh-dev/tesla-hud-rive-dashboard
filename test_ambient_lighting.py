"""Ambient LED footer binding contract."""
import unittest
import xml.etree.ElementTree as ET
from generate import ROOT,Scene,PROPERTIES,IDS


class AmbientLightingTest(unittest.TestCase):
    def test_approved_export_uses_current_dashpilot_contract(self):
        document=ET.parse(ROOT/'designs/model-y-juniper-stealth-grey/scene.rml').getroot()
        model=document.find('ViewModel')
        properties={p.get('name'):p for p in model if p.get('name','').startswith('ambientLighting')}
        self.assertEqual(set(properties),{'ambientLightingColor','ambientLightingBrightness',
                                          'ambientLightingAvailable'})
        for name,kind in (('ambientLightingColor','Color'),('ambientLightingBrightness','Number'),
                          ('ambientLightingAvailable','Boolean')):
            self.assertEqual(properties[name].tag,'ViewModelProperty'+kind)
            self.assertEqual(properties[name].get('id'),IDS[name])
            bindings=[b for b in document.iter('DataBindContext')
                      if b.get('sourcePathIds')==f'1:1-{IDS[name]}']
            if name == 'ambientLightingBrightness':
                self.assertFalse(bindings, 'brightness must not affect the footer')
            else:
                self.assertTrue(bindings,name)
                self.assertEqual({b.get('propertyKey') for b in bindings},{'37' if kind=='Color' else '13'})

    def test_host_properties_keep_types_and_existing_ids(self):
        expected={'ambientLightingColor':'Color','ambientLightingBrightness':'Number',
                  'ambientLightingAvailable':'Boolean'}
        for name,kind in expected.items():
            self.assertEqual(PROPERTIES[name][0],kind)
        self.assertFalse(PROPERTIES['ambientLightingAvailable'][1])
        self.assertEqual(PROPERTIES['ambientLightingBrightness'][1],0)
        self.assertEqual(IDS['egoSpeed'],'1:10')
        self.assertEqual(IDS['ambientLightingAvailable'],'1:54')
        self.assertNotIn('1:100',IDS.values())

    def test_footer_uses_low_led_accent_and_theme_ink(self):
        document=Scene().build()
        main=document.find("Artboard[@name='Newhaven']")
        helpers=main.find("Node[@name='Ambient footer computation']")
        self.assertIsNotNone(helpers)
        self.assertIsNone(helpers.find('.//LinearGradient'))
        footer=main.find(".//LayoutComponent[@name='Invisible status region 20 percent']")
        gradient=footer.find("LayoutComponent[@name='Footer color field']/Fill[@name='Ambient LED backing']/LinearGradient")
        self.assertIsNotNone(gradient)
        park_rail=footer.find("LayoutComponent[@name='Footer color field']/LayoutComponent[@name='Park LED rail backing']")
        self.assertIsNotNone(park_rail)
        self.assertEqual(park_rail.get('height'), '14.4')
        self.assertIsNotNone(park_rail.find("DataBindContext[@propertyKey='18']"))
        self.assertEqual([stop.get('position') for stop in gradient.findall('GradientStop')],
                         ['0','0.54','0.64','0.73','0.79','0.8','0.85','1'])
        self.assertIsNone(footer.find(".//Fill[@name='Ambient footer background']"))
        for style in footer.iter('TextStylePaint'):
            fill = style.find('Fill/SolidColor')
            self.assertIsNotNone(fill)
            self.assertIsNone(style.find("Stroke[@name='Footer text outline']"))
            self.assertEqual({b.get('sourcePathIds') for b in fill},
                             {f"1:1-{IDS['darkMode']}"})


if __name__=='__main__':
    unittest.main()
