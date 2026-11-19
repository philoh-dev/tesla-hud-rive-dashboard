"""Ambient binding contract and restrained, independently gated glow."""
import unittest
from generate import Scene,PROPERTIES,IDS


class AmbientLightingTest(unittest.TestCase):
    def test_host_properties_keep_types_and_existing_ids(self):
        expected={'ambientLightingColor':'Color','ambientLightingHex':'String',
                  'ambientLightingRed':'Number','ambientLightingGreen':'Number',
                  'ambientLightingBlue':'Number','ambientLightingBrightness':'Number',
                  'ambientLightingEnableEffectRaw':'Number',
                  'ambientLightingSectionMaskRaw':'Number','ambientLightingAvailable':'Boolean'}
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
        for raw in ('ambientLightingEnableEffectRaw','ambientLightingSectionMaskRaw'):
            self.assertFalse(any(b.get('sourcePathIds')==f'1:1-{IDS[raw]}' for b in glow.iter('DataBindContext')))


if __name__=='__main__':
    unittest.main()
