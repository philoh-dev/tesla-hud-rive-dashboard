"""Ambient binding contract and restrained, independently gated glow."""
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
            self.assertTrue(bindings,name)
            self.assertEqual({b.get('propertyKey') for b in bindings},{'38' if kind=='Color' else '18'})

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

    def test_glow_uses_color_and_separate_availability_brightness_gates(self):
        document=Scene().build()
        main=document.find("Artboard[@name='Newhaven']")
        glow=main.find("Node[@name='Ambient lighting availability']")
        self.assertEqual(glow[0].get('sourcePathIds'),f"1:1-{IDS['ambientLightingAvailable']}")
        brightness=glow.find("Node[@name='Ambient lighting brightness']")
        self.assertEqual(brightness[0].get('sourcePathIds'),f"1:1-{IDS['ambientLightingBrightness']}")
        gradient=glow.find('.//LinearGradient')
        self.assertEqual(gradient[0][0].get('sourcePathIds'),f"1:1-{IDS['ambientLightingColor']}")
        self.assertEqual(gradient[0][0].get('propertyKey'),'38')
        self.assertEqual(gradient[-1].get('colorValue'),'00000000')
        sources={b.get('sourcePathIds') for b in glow.iter('DataBindContext')}
        self.assertEqual(sources,{f'1:1-{IDS[name]}' for name in
                         ('ambientLightingColor','ambientLightingBrightness','ambientLightingAvailable')})


if __name__=='__main__':
    unittest.main()
