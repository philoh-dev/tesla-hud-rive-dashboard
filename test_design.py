"""Asset fidelity and Newhaven composition regression checks (stdlib only)."""
import unittest
import math
import hashlib
import json
import xml.etree.ElementTree as ET

from generate import (ASSETS, IMAGE_IDS, ROOT, Scene, ROAD_RATE, PROPERTIES, IDS,
                      VEHICLES, JUNIPER_VEHICLES, vehicle_assets, turn_signal_points, FORMULAS)


class NewhavenDesignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = Scene().build()

    def test_bundled_assets_match_original_source_checksums(self):
        manifest=json.loads((ROOT/'assets/manifest.json').read_text())
        expected={path for vehicle in VEHICLES for path in vehicle_assets(vehicle).values()}
        from vehicle_angles import POSE_ASSETS
        from juniper_variants import PROJECTED_JUNIPERS
        expected.update(POSE_ASSETS.values())
        expected.update(f'assets/vehicle/{v}/view-angles/ego-back-left-middle.png' for v in PROJECTED_JUNIPERS if v!=VEHICLES[0])
        expected.add('assets/unrestricted-speed.svg')
        expected.update(f'fonts/{name}' for name in ('Inter-Regular.ttf','Inter-Medium.ttf',
                                                    'Inter-SemiBold.ttf','Inter-OFL.txt'))
        self.assertEqual(set(manifest['sha256']),expected)
        for path,digest in manifest['sha256'].items():
            with self.subTest(asset=path):
                self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest)

    def test_all_vehicle_views_use_original_image_assets(self):
        names = {image.get('name') for image in self.scene.iter('Image')}
        for name in ('Park front three-quarter vehicle', 'Driving ego vehicle',
                     'left red vehicle', 'left grey vehicle', 'right red vehicle', 'right grey vehicle'):
            self.assertIn(name, names)

    def test_other_vehicles_keep_shared_assets_and_layout(self):
        expected=Scene(VEHICLES[1]).build()
        for asset in expected.iter('ImageAsset'):
            if asset.get('name') in ('ego','park'):
                asset.set('file',ASSETS[asset.get('name')])
        parent=expected.find(".//Node[@name='Native 800 pixel scene']")
        parent.remove(parent.find("Node[@name='Park ground']"))
        for vehicle in (v for v in VEHICLES if v not in JUNIPER_VEHICLES):
            with self.subTest(vehicle=vehicle):
                scene=Scene(vehicle).build()
                assets={asset.get('name'):asset.get('file') for asset in scene.iter('ImageAsset')}
                self.assertEqual(assets,vehicle_assets(vehicle))
                for name,path in ASSETS.items():
                    if name not in ('ego','park'):
                        self.assertEqual(assets[name],path)
                for asset in scene.iter('ImageAsset'):
                    if asset.get('name') in ('ego','park'):
                        asset.set('file',ASSETS[asset.get('name')])
                parent=scene.find(".//Node[@name='Native 800 pixel scene']")
                parent.remove(parent.find("Node[@name='Park ground']"))
                self.assertEqual(ET.tostring(scene),ET.tostring(expected))

    def test_juniper_stealth_grey_uses_approved_layout(self):
        native=self.scene.find(".//Node[@name='Native 800 pixel scene']")
        for side,x in (('left',240),('right',560)):
            car=native.find(f"Node[@name='{side} blind spot']")
            self.assertEqual(float(car.get('x')),x)
            self.assertEqual(float(car.get('y')),292)
            for image in car.iter('Image'):
                self.assertGreater(float(image.get('scaleX','1')),0)
                self.assertEqual(float(image.get('rotation','0')),0)
            placement=car.find(f".//Node[@name='{side} projected lane placement']")
            self.assertGreater(float(placement.get('scaleY')),0)
            self.assertEqual(math.copysign(1,float(placement.get('scaleX'))),-1 if side=='right' else 1)
        ego=native.find("Node[@name='Driving ego vehicle view selector']")
        from myj_projection import EGO_CHASE_Y, EGO_CHASE_SCALE, EGO_WIDTH_GAIN, CONTACT_Y
        self.assertEqual(float(ego.get('x')),400)
        self.assertAlmostEqual(float(ego.get('y')),EGO_CHASE_Y)
        self.assertAlmostEqual(float(ego.get('scaleX')),EGO_CHASE_SCALE*EGO_WIDTH_GAIN)
        self.assertAlmostEqual(float(ego.get('scaleY')),EGO_CHASE_SCALE)
        self.assertAlmostEqual(float(ego.get('y'))+(1003-599.5)*EGO_CHASE_SCALE,CONTACT_Y)
        assets=vehicle_assets(VEHICLES[0])
        for color in ('grey','red'):
            self.assertEqual(assets['left_'+color],assets['right_'+color])
            self.assertTrue(assets['left_'+color].endswith(f'/view-angles/{color}-rear-hood.png'))

    def test_juniper_variants_share_the_approved_scene(self):
        from juniper_variants import PROJECTED_JUNIPERS
        def template(vehicle):
            scene=Scene(vehicle).build()
            for asset in scene.iter('ImageAsset'):
                if asset.get('name') in ('ego','park','Angle ego'):
                    asset.set('file',asset.get('name'))
            native=scene.find(".//Node[@name='Native 800 pixel scene']")
            native.remove(native.find("Node[@name='Park ground']"))
            native.remove(native.find("Node[@name='Driving tire and chassis contact']"))
            return ET.tostring(scene)
        expected=template(VEHICLES[0])
        for vehicle in PROJECTED_JUNIPERS:
            with self.subTest(vehicle=vehicle):
                self.assertEqual(template(vehicle),expected)
                chase='drive-chase-reference.png' if vehicle==VEHICLES[0] else 'drive-chase.png'
                self.assertEqual(vehicle_assets(vehicle)['ego'],f'assets/vehicle/{vehicle}/{chase}')
                self.assertEqual(vehicle_assets(vehicle)['park'],f'assets/vehicle/{vehicle}/park.png')

    def test_unknown_vehicle_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'Unsupported vehicle'):
            Scene('../unknown')

    def test_all_highland_paint_variants_are_registered(self):
        for color in ('stealth-grey','pearl-white-multi-coat','marine-blue',
                      'diamond-black','ultra-red','quicksilver'):
            self.assertIn('model-3-highland-'+color,VEHICLES)

    def test_legacy_model_y_is_a_separate_vehicle_with_its_own_assets(self):
        vehicle='model-y-legacy-deep-blue-metallic'
        self.assertIn(vehicle,VEHICLES)
        assets=vehicle_assets(vehicle)
        for name in ('ego','park'):
            view='drive' if name=='ego' else 'park'
            self.assertEqual(assets[name],f'assets/vehicle/{vehicle}/{view}.png')
            self.assertNotEqual(assets[name],ASSETS[name])
        self.assertEqual({key:path for key,path in assets.items() if key not in ('ego','park')},
                         {key:path for key,path in ASSETS.items() if key not in ('ego','park')})
        for view,dimensions in (('park',(410,307)),('drive',(122,136))):
            data=(ROOT/f'assets/vehicle/{vehicle}/{view}.png').read_bytes()
            self.assertEqual(data[:8],b'\x89PNG\r\n\x1a\n')
            self.assertEqual((int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')),dimensions)
            self.assertEqual(data[25],6,'Vehicle sprites must retain RGBA alpha')

    def test_legacy_paint_variants_have_dedicated_assets_and_matching_ground(self):
        from park_ground import park_ground_outline
        for paint in ('pearl-white-multi-coat','midnight-silver-metallic'):
            vehicle='model-y-legacy-'+paint
            with self.subTest(vehicle=vehicle):
                self.assertIn(vehicle,VEHICLES)
                for role,view,width,height in (('park','park',410,307),('ego','drive',122,136)):
                    path=vehicle_assets(vehicle)[role]
                    self.assertEqual(path,f'assets/vehicle/{vehicle}/{view}.png')
                    data=(ROOT/path).read_bytes()
                    self.assertEqual(data[:8],b'\x89PNG\r\n\x1a\n')
                    self.assertEqual((int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')),
                                     (width,height))
                    self.assertEqual(data[25],6,'Vehicle sprites must retain RGBA alpha')
                self.assertEqual(park_ground_outline(vehicle),
                                 park_ground_outline('model-y-legacy-deep-blue-metallic'))

    def test_turn_signals_are_original_mirrored_vectors(self):
        left=turn_signal_points('left')
        self.assertEqual(turn_signal_points('right'),[(-x,y) for x,y in left])
        for side,x in (('left',300),('right',500)):
            with self.subTest(side=side):
                arrow=self.scene.find(f".//Node[@name='{side} turn signal']")
                self.assertEqual((arrow.get('x'),arrow.get('y')),(str(x),'42'))
                self.assertEqual(list(arrow.iter('Image')),[])
                path=arrow.find('Shape/PointsPath')
                self.assertEqual(path.get('isClosed'),'true')
                points=[(float(v.get('x')),float(v.get('y'))) for v in path]
                self.assertEqual(points,turn_signal_points(side))
                self.assertTrue(all(v.get('radius')=='1.2' for v in path))
                self.assertEqual(arrow.find('Shape/Fill/SolidColor').get('colorValue'),'FF35D774')
                self.assertEqual(arrow.find('DataBindContext').get('sourcePathIds'),
                                 f'1:1-{IDS[side+"Blinker"]}')
        for name in ('turn-left.png','turn-right.png'):
            self.assertFalse((ROOT/'assets'/name).exists())
        self.assertFalse(any(key.startswith('turn_') for key in ASSETS))

    def test_generic_vehicle_has_dedicated_rgba_assets(self):
        self.assertIn('generic-vehicle',VEHICLES)
        assets=vehicle_assets('generic-vehicle')
        for name,view,size in (('ego','drive',(111,124)),('park','park',(410,307))):
            self.assertEqual(assets[name],f'assets/vehicle/generic-vehicle/{view}.png')
            data=(ROOT/assets[name]).read_bytes()
            self.assertEqual(data[:8],b'\x89PNG\r\n\x1a\n')
            self.assertEqual((int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')),size)
            self.assertEqual(data[25],6)

    def test_vector_turn_signal_keeps_off_dim_bright_states(self):
        for side in ('left','right'):
            for state,opacity in ((0,0),(1,.5),(2,1)):
                with self.subTest(side=side,state=state):
                    result=eval(FORMULAS[side+' Arrow'],{'__builtins__':{}},
                                dict(input=state,max=max,min=min,sqrt=math.sqrt,pow=pow))
                    self.assertEqual(result,opacity)

    def test_turn_signal_has_shorter_shaft_and_larger_triangle(self):
        tip, head_top, neck_top, tail_top, *_ = turn_signal_points('left')
        self.assertEqual(tail_top[0] - neck_top[0], 9)
        self.assertEqual(head_top[0] - tip[0], 23)
        self.assertEqual(abs(head_top[1]) * 2, 36)
        self.assertEqual(neck_top[1], -7)
        self.assertEqual(abs(tail_top[1]) * 2, 14)

    def test_cruise_set_speed_visibility_and_inter_font(self):
        self.assertEqual(PROPERTIES['accSetSpeed'][0], 'Number')
        self.assertEqual(PROPERTIES['selfdriveActive'], ('Boolean', False))
        self.assertIsNone(self.scene.find(".//StateMachineLayer[@name='Cruise assist visibility']"))
        cruise = self.scene.find(".//Node[@name='Cruise set speed']")
        anchor=self.scene.find(".//Node[@name='Cruise anchor']")
        self.assertEqual(anchor.get('x'), '-108')
        self.assertIsNone(anchor.get('opacity'))
        self.assertEqual(anchor.findall('DataBindContext'),[])
        binding = cruise.find('DataBindContext')
        self.assertEqual(binding.get('sourcePathIds'), f"1:1-{IDS['accSetSpeed']}")
        self.assertEqual(binding.get('propertyKey'),'18')
        mapper=self.scene.find(f"DataConverterRangeMapper[@id='{binding.get('converterId')}']")
        self.assertIsNotNone(mapper)
        self.assertEqual([mapper.get(k) for k in ('minInput','maxInput','minOutput','maxOutput')],['0','1','0','1'])
        self.assertEqual([mapper.get(k) for k in ('clampLower','clampUpper')],['true','true'])
        self.assertFalse(any(obj.get('objectId') in (anchor.get('id'),cruise.get('id'))
                             for obj in self.scene.iter('KeyedObject')))
        value = cruise.find("Text[@name='Cruise speed value']")
        style = value.find('TextStylePaint')
        self.assertEqual(style.get('fontAssetId'), '2:900')
        self.assertEqual(style.get('styleName'), 'Regular')
        self.assertEqual(value.find('TextValueRun/DataBindContext').get('sourcePathIds'),
                         f"1:1-{IDS['accSetSpeed']}")
        self.assertEqual(style.get('familyName'), 'Inter')
        caption=cruise.find("Text[@name='Cruise MAX label']")
        bindings=caption.findall('TextStylePaint/Fill/SolidColor/DataBindContext')
        self.assertEqual({b.get('propertyKey') for b in bindings},{'118','136','210'})
        self.assertTrue(all(b.get('sourcePathIds')==f"1:1-{IDS['adasOn']}" for b in bindings))

    def test_approved_inter_weights_are_used_consistently(self):
        expected={'Current speed':('2:900','Regular'), 'Cruise speed value':('2:900','Regular'),
                  'Speed limit value':('2:901','SemiBold'), 'Cruise MAX label':('2:901','SemiBold'),
                  'Current speed mph':('2:900','Regular'), 'Gear D':('2:902','Medium'),
                  'Battery percentage':('2:902','Medium')}
        for name,(identity,weight) in expected.items():
            style=self.scene.find(f".//Text[@name='{name}']/TextStylePaint")
            self.assertEqual((style.get('fontAssetId'),style.get('styleName')),(identity,weight))
            self.assertEqual(style.get('familyName'),'Inter')
        self.assertEqual({a.get('file') for a in self.scene.iter('FontAsset')},
                         {'fonts/Inter-Regular.ttf','fonts/Inter-Medium.ttf','fonts/Inter-SemiBold.ttf'})

    def test_speed_readout_uses_fixed_two_digit_anchor(self):
        cluster=self.scene.find(".//Node[@name='Speed and power']")
        for name,label in (('Current speed','km/h'),('Current speed mph','mph')):
            text=cluster.find(f"Text[@name='{name}']")
            self.assertEqual((text.get('x'),text.get('y'),text.get('width'),text.get('alignValue')),
                             ('-119','23','240','right'))
            runs=text.findall('TextValueRun')
            self.assertEqual(len(runs),2)
            self.assertEqual(runs[1].get('text'),'')
            unit=cluster.find(f"Text[@name='Fixed speed unit {label}']")
            self.assertEqual((unit.get('x'),unit.get('y'),unit.get('width')),
                             ('123','93','65'))
            style=unit.find('TextStylePaint')
            self.assertEqual((style.get('fontAssetId'),style.get('fontSize')),('2:902','21.25'))
            self.assertEqual(style.find('Fill/SolidColor').get('colorValue'),'FFB8C1C5')
            self.assertIsNotNone(text.find('DataBindContext'))
            self.assertEqual(text.findall("DataBindContext[@propertyKey='13']"),[])
        self.assertIsNone(self.scene.find("DataConverterFormula[@name='Unit position']"))

    def test_device_battery_widgets_and_phone_bindings(self):
        car=self.scene.find(".//Node[@name='Known battery']")
        self.assertIsNone(car.find("Node[@name='Car battery device icon']"))
        self.assertEqual(car.get('x'),'54')
        phone_setting=self.scene.find(".//Node[@name='Phone battery setting']")
        self.assertIsNotNone(self.scene.find(".//LayoutComponent[@name='Gear anchor']/Node[@name='Phone battery setting']"))
        self.assertEqual(phone_setting.get('x'),'-190')
        self.assertIsNone(car.find(".//Shape[@name='Car side silhouette']"))
        setting=phone_setting.find('DataBindContext')
        self.assertEqual(setting.get('sourcePathIds'),f"1:1-{IDS['showPhoneBattery']}")
        self.assertEqual(setting.get('converterId'),'2:3')
        phone=phone_setting.find("Node[@name='Known phone battery']")
        icon=phone.find("Node[@name='Phone battery device icon']")
        self.assertIsNotNone(icon)
        car_frame=car.find("Shape[@name='Battery frame']/Fill/SolidColor")
        phone_outline=icon.find("Shape[@name='Phone outline']/Stroke/SolidColor")
        self.assertEqual(phone_outline.get('colorValue'),car_frame.get('colorValue'))
        self.assertEqual(phone_outline.findall('DataBindContext'),[])
        fill=icon.find("Shape[@name='Phone charge']/Rectangle")
        self.assertEqual(fill.find('DataBindContext').get('propertyKey'),'21')
        self.assertIsNotNone(icon.find("Shape[@name='Phone empty interior']"))
        self.assertIsNone(phone.find(".//Shape[@name='Phone battery frame']"))
        self.assertEqual(phone.find('DataBindContext').get('sourcePathIds'),f"1:1-{IDS['phoneBattery']}")
        value=phone.find(".//Text[@name='Phone battery percentage']/TextValueRun/DataBindContext")
        self.assertEqual(value.get('sourcePathIds'),f"1:1-{IDS['phoneBattery']}")
        for number,percent,known in ((-1,0,0),(0,0,1),(9,9,1),(78,78,1),(99.9,99,1),(100,100,1),(150,100,1)):
            env=dict(input=number,min=min,max=max,floor=math.floor)
            self.assertEqual(eval(FORMULAS['Phone Battery Percent'],{'__builtins__':{}},env),percent)
            self.assertEqual(eval(FORMULAS['Phone Battery Known'],{'__builtins__':{}},env),known)

    def test_accelerator_pedal_badge_tracks_valid_press(self):
        self.assertEqual(IDS['accelPedalPos'],'13:1')
        self.assertEqual(IDS['accelPedalAvailable'],'13:2')
        badge=self.scene.find(".//LayoutComponent[@name='Gear anchor']/Node[@name='Accelerator pedal indicator']")
        self.assertIsNotNone(badge)
        self.assertEqual(badge.find('DataBindContext').get('sourcePathIds'),'1:1-13:2')
        self.assertIsNone(badge.find("Shape[@name='Pedal badge background']"))
        self.assertFalse(any(shape.get('name','').startswith('Pedal level') for shape in badge.findall('Shape')))
        self.assertEqual(badge.find("Shape[@name='Pedal face']/Rectangle").get('height'),'25')
        value=badge.find("Text[@name='Pedal percentage']")
        self.assertGreater(float(value.get('x')),20)
        self.assertEqual(value.find('TextValueRun/DataBindContext').get('sourcePathIds'),'1:1-13:1')
        self.assertEqual(float(value.get('x'))-20,11)
        self.assertEqual(badge.get('x'),'-400')
        self.assertEqual(badge.find("Text[@name='Pedal percent sign']/DataBindContext").get('sourcePathIds'),'1:1-13:1')
        self.assertIsNone(badge.find("Shape[@name='Pedal stem']"))
        self.assertLess(list(badge).index(badge.find("Shape[@name='Pedal rib 13']")),
                        list(badge).index(badge.find("Shape[@name='Pedal face']")))
        approved=ET.parse(ROOT/'designs/model-y-juniper-stealth-grey/scene.rml').getroot()
        approved_badge=approved.find(".//Node[@name='Accelerator pedal indicator']")
        self.assertLess(list(approved_badge).index(approved_badge.find("Shape[@name='Pedal rib 13']")),
                        list(approved_badge).index(approved_badge.find("Shape[@name='Pedal face']")))

    def test_kickdown_alert_uses_threshold_and_enable_input(self):
        self.assertEqual(PROPERTIES['kickdownEnabled'],('Boolean',False))
        self.assertEqual(PROPERTIES['kickdownThreshold'],('Number',80))
        self.assertEqual(IDS['kickdownEnabled'],'13:3')
        self.assertEqual(IDS['kickdownThreshold'],'13:4')
        gate=self.scene.find(".//LayoutComponent[@name='Road center']/Node[@name='Kickdown valid pedal gate']")
        self.assertEqual(gate.find('DataBindContext').get('sourcePathIds'),'1:1-13:2')
        alert=gate.find("Text[@name='Kickdown alert']")
        self.assertIsNotNone(alert)
        self.assertEqual((alert.get('x'), alert.get('width')), ('-240', '480'))
        self.assertEqual(alert.find('TextValueRun').get('text'),'KICKDOWN')
        binding=alert.find('DataBindContext')
        self.assertEqual(binding.get('sourcePathIds'),'1:1-13:3')
        formula=next(c for c in self.scene.findall('DataConverterFormula')
                     if c.get('name')=='Kickdown threshold reached')
        sources={b.get('sourcePathIds') for b in formula.iter('DataBindContext')}
        self.assertIn('1:1-13:1',sources)
        self.assertIn('1:1-13:4',sources)
        approved=ET.parse(ROOT/'designs/model-y-juniper-stealth-grey/scene.rml').getroot()
        approved_gate=approved.find(".//LayoutComponent[@name='Road center']/Node[@name='Kickdown valid pedal gate']")
        self.assertEqual(approved_gate.find('DataBindContext').get('sourcePathIds'),'1:1-13:2')
        self.assertIsNotNone(approved_gate.find("Text[@name='Kickdown alert']"))

    def test_power_rail_uses_responsive_footer_artboard(self):
        cluster=self.scene.find("Artboard[@name='Footer power bar']")
        for name in ('Consumption fill','Recuperation fill','Power track'):
            shape=cluster.find(f"Shape[@name='{name}']")
            self.assertEqual(shape.get('x'),'450')
            rectangle=shape.find('Rectangle')
            self.assertEqual(rectangle.get('height'),'14.4')
        slot=self.scene.find(".//LayoutComponent[@name='Bottom power bar slot']")
        self.assertIsNotNone(slot)
        self.assertIsNotNone(self.scene.find(
            ".//LayoutComponent[@name='Footer color field']/LayoutComponent[@name='Bottom power bar slot']"))
        self.assertEqual(slot.get('width'),'100')
        style=slot.find('LayoutComponentStyle')
        self.assertEqual(style.get('positionBottom'),'0')
        self.assertEqual(style.get('positionLeft'),'0')

    def test_car_and_phone_battery_percentages_have_matching_typography(self):
        for car_name,phone_name in (('Battery percentage','Phone battery percentage'),
                                    ('Percent sign','Phone percent sign')):
            car=self.scene.find(f".//Text[@name='{car_name}']/TextStylePaint")
            phone=self.scene.find(f".//Text[@name='{phone_name}']/TextStylePaint")
            for key in ('fontSize','fontAssetId','familyName','styleName'):
                self.assertEqual(car.get(key),phone.get(key))
            self.assertEqual(phone.get('fontSize'),'18')
        car=self.scene.find(".//Node[@name='Known battery']")
        for name in ('Battery charge','Battery empty','Battery frame','Battery terminal'):
            self.assertEqual(car.find(f"Shape[@name='{name}']").get('y'),'12')
        phone=self.scene.find(".//Node[@name='Known phone battery']")
        gauge=phone.find("Node[@name='Phone battery gauge']")
        self.assertEqual(gauge.get('x'),'20')
        # Both percentages start 11 native units after the rightmost icon pixel.
        self.assertEqual(float(car.find(".//Text[@name='Battery percentage']").get('x'))-43,
                         float(gauge.get('x'))+float(gauge.find("Text[@name='Phone battery percentage']").get('x'))-14)

    def test_odometer_has_inline_contrasting_km_suffix_and_live_host_bindings(self):
        setting=self.scene.find(".//Node[@name='Odometer setting']")
        self.assertEqual(setting.get('x'),'320')
        self.assertEqual(setting.find('DataBindContext').get('sourcePathIds'),
                         f"1:1-{IDS['showOdometer']}")
        for name in ('Metric','Imperial'):
            for count in range(1,5):
                text=setting.find(f".//Text[@name='{name} odometer {count} groups']")
                runs=text.findall('TextValueRun')
                self.assertEqual(len(runs),count*2)
                self.assertEqual(runs[-1].get('text'),'km')
                self.assertEqual([r.get('text') for r in runs if r.get('name')=='Thousands separator'],
                                 ['.']*(count-1))
                self.assertEqual(runs[0].find('DataBindContext').get('sourcePathIds'),
                                 f"1:1-{IDS['odometer']}")
                style=text.find(f"TextStylePaint[@id='{runs[-1].get('styleId')}']")
                color=style.find('Fill/SolidColor')
                self.assertEqual(color.get('colorValue'),'FFFFFFFF')
                self.assertEqual({b.get('sourcePathIds') for b in color},
                                 {f"1:1-{IDS['darkMode']}"})
        pad=self.scene.find("DataConverterStringPad[@name='Odometer three digits']")
        self.assertEqual((pad.get('text'),pad.get('length')),('0','3'))
        for value,expected in ((0,0),(12345.9,12345),(999999,999999)):
            self.assertEqual(eval(FORMULAS['Odometer Km'],{'__builtins__':{}},
                                  dict(input=value,max=max,floor=math.floor)),expected)
        self.assertEqual(eval(FORMULAS['Odometer Imperial To Km'],{'__builtins__':{}},
                              dict(input=1000,max=max,floor=math.floor)),1609)

    def test_autopilot_uses_flat_host_compatible_boolean_binding(self):
        self.assertEqual(PROPERTIES['adasOn'][0], 'Boolean')
        for selector in (".//Image[@name='Autopilot']", ".//Node[@name='Assist lanes']"):
            binding = self.scene.find(selector + '/DataBindContext')
            self.assertEqual(binding.attrib, dict(sourcePathIds=f"1:1-{IDS['adasOn']}",
                                                 propertyKey='18', converterId='2:3'))
        converter = self.scene.find("DataConverterGroup[@id='2:3']")
        self.assertEqual([item.get('converterId') for item in converter], ['2:2', '2:4'])
        self.assertIsNotNone(self.scene.find("DataConverterToString[@id='2:2']"))
        self.assertIsNotNone(self.scene.find("DataConverterToNumber[@id='2:4']"))
        self.assertIsNone(self.scene.find("DataConverterFormula[@name='Assist active']"))

    def test_original_aspect_and_80_20_regions(self):
        main = self.scene.find("Artboard[@name='Newhaven']")
        self.assertEqual((main.get('width'), main.get('height')), ('1800','1080'))
        main_region = main.find(".//LayoutComponent[@name='Driving region 80 percent']")
        footer = main.find(".//LayoutComponent[@name='Invisible status region 20 percent']")
        self.assertEqual(main_region.get('fractionalHeight'), '4')
        self.assertEqual(footer.get('fractionalHeight'), '1')
        for region in (main_region,footer):
            style=region.find('LayoutComponentStyle')
            self.assertEqual(style.get('layoutHeightScaleType'),'fill')

    def test_edges_and_center_use_independent_responsive_columns(self):
        driving=self.scene.find("Artboard[@name='Newhaven']//LayoutComponent[@name='Driving region 80 percent']")
        road=driving.find("LayoutComponent[@name='Road scene pane']")
        metrics=driving.find("LayoutComponent[@name='Metrics pane']")
        self.assertEqual(road.get('width'),'66.6666667')
        self.assertEqual(metrics.get('width'),'33.3333333')
        self.assertEqual(road.find('LayoutComponentStyle').get('widthUnitsValue'),'percent')
        self.assertEqual(metrics.find('LayoutComponentStyle').get('widthUnitsValue'),'percent')
        self.assertIsNotNone(road.find("LayoutComponent[@name='Road center']"))
        self.assertIsNotNone(metrics.find("LayoutComponent[@name='Left edge']"))
        self.assertIsNotNone(metrics.find("LayoutComponent[@name='Right edge']"))
        self.assertEqual([box.get('name') for box in metrics.findall('LayoutComponent')],
                         ['Right edge', 'Left edge'])
        speed=self.scene.find(".//Text[@name='Current speed']")
        speed_group=next(node for node in self.scene.iter('Node') if speed in node)
        self.assertEqual(speed_group.get('scaleX'),'2.8')
        for name in ('Left edge','Right edge','Battery left','Gear right'):
            box=self.scene.find(f".//LayoutComponent[@name='{name}']")
            self.assertEqual(box.find('LayoutComponentStyle').get('layoutWidthScaleType'),'fill')
        for name in ('Right edge','Gear right'):
            style=self.scene.find(f".//LayoutComponent[@name='{name}']/LayoutComponentStyle")
            self.assertEqual(style.get('layoutAlignmentType'),'topRight')
        self.assertEqual(speed_group.get('x'),'242')
        self.assertEqual(speed_group.get('y'),'-143')
        self.assertIsNone(self.scene.find(".//LayoutComponent[@name='Speed cluster anchor']"))
        road_artwork=road.find(".//Node[@name='Native 800 pixel scene']")
        self.assertEqual(road_artwork.get('scaleX'),'2.4')
        self.assertEqual(road_artwork.get('scaleY'),'2.4')
        self.assertEqual(road_artwork.get('x'),'-960')
        self.assertEqual(road_artwork.get('y'),'-105')
        approved=ET.parse(ROOT/'designs/model-y-juniper-stealth-grey/scene.rml').getroot()
        for arrow_id in ('0:177', '0:187'):
            self.assertEqual(approved.find(f".//Node[@id='{arrow_id}']").get('y'),'91')
        center_binding=speed_group.find("DataBindContext[@propertyKey='13']")
        self.assertIsNotNone(center_binding)
        self.assertEqual(center_binding.get('sourcePathIds'),f"1:1-{IDS['egoSpeed']}")
        for name in ('Autopilot above km/h','Autopilot above mph'):
            badge=approved.find(f".//Node[@name='{name}']")
            self.assertEqual(badge.get('scaleX'),'1.65')
            self.assertEqual(badge.get('scaleY'),'1.65')
            self.assertEqual(badge.get('y'),'35')
        park_pane=approved.find(".//LayoutComponent[@name='Park full-width pane']")
        self.assertEqual(park_pane.get('width'),'100')
        park_artwork=park_pane.find(".//Node[@name='Park centered artwork']")
        self.assertIsNotNone(park_artwork.find("Image[@id='0:145']"))
        self.assertIsNotNone(park_artwork.find("Node[@id='0:889']"))
        for gate in (approved.find(".//Node[@name='Autopilot outside Park']"),
                     approved.find(".//Node[@id='0:207']")):
            binding=gate.find("DataBindContext[@propertyKey='18']")
            self.assertEqual(binding.get('sourcePathIds'),f"1:1-{IDS['gear']}")
        for converter in approved.findall('DataConverterFormula'):
            if converter.get('name','').endswith('unit center responsive'):
                expected='641'
                self.assertEqual(converter.find('FormulaTokenValue').get('operationValue'),expected)
        self.assertEqual(
            len([formula for formula in approved.findall('DataConverterFormula')
                 if formula.get('name','').endswith('unit center responsive')]),2)
        for name in ('Road center','Autopilot center'):
            box=self.scene.find(f".//LayoutComponent[@name='{name}']")
            self.assertEqual(box.get('width'),'0')

    def test_host_theme_setting_drives_background_speed_and_neutral_lanes(self):
        self.assertEqual(PROPERTIES['darkMode'],('Boolean',True))
        self.assertIn('darkModeBackgroundGray',PROPERTIES)
        main=self.scene.find("Artboard[@name='Newhaven']")
        background=main.find('Fill/SolidColor')
        speed=main.find(".//Text[@name='Current speed']/TextStylePaint/Fill/SolidColor")
        self.assertEqual(background.get('colorValue'),'FF000000')
        neutral=[c for c in self.scene.findall(".//Node[@name='Neutral lanes']//GradientStop")
                 if c.get('colorValue').startswith('FF')]
        self.assertTrue(neutral)
        face=main.find(".//Shape[@name='Sign face']/Fill/SolidColor")
        for color in (background,speed,face,*neutral):
            bindings=color.findall('DataBindContext')
            self.assertEqual({b.get('propertyKey') for b in bindings},{'118','136','210'})
            self.assertTrue(all(b.get('sourcePathIds')==f"1:1-{IDS['darkMode']}" for b in bindings))
        assist=[c for c in self.scene.findall(".//Node[@name='Assist lanes']//GradientStop")
                if c.get('colorValue').startswith('FF')]
        self.assertTrue(assist)
        for color in assist:
            self.assertEqual(color.get('colorValue'),'FF0071FF')
            self.assertEqual(color.findall('DataBindContext'),[])

    def test_no_substitute_theme_or_script(self):
        text = ET.tostring(self.scene, encoding='unicode')
        self.assertNotIn('HORIZON', text)
        self.assertNotIn('<Script', text)
        for name in ('Identity', 'Power caption', 'Gear caption', 'Active blue disk'):
            self.assertNotIn(f'name="{name}"', text)

    def test_smaller_limit_font_and_centered_autopilot(self):
        limit = self.scene.find(".//Text[@name='Speed limit value']/TextStylePaint")
        self.assertEqual(limit.get('fontSize'), '36')
        anchor = self.scene.find(".//Node[@name='Autopilot anchor']")
        self.assertEqual((anchor.get('scaleX'), anchor.get('scaleY')), ('2.025', '2.025'))
        self.assertEqual((anchor.get('x'), anchor.get('y')), ('0', '108'))
        border = self.scene.find(".//Shape[@name='Sign red border']/Ellipse")
        self.assertEqual((border.get('width'), border.get('height')), ('96', '96'))
        face = self.scene.find(".//Shape[@name='Sign face']/Ellipse")
        self.assertEqual((face.get('width'), face.get('height')), ('81', '81'))

    def test_unrestricted_limit_replaces_155_sign(self):
        normal=self.scene.find(".//Node[@name='Known speed limit']")
        unrestricted=self.scene.find(".//Node[@name='Unrestricted speed limit']")
        self.assertIsNotNone(unrestricted)
        self.assertEqual((normal.get('x'),normal.get('y')),
                         (unrestricted.get('x'),unrestricted.get('y')))
        self.assertEqual((normal.get('scaleX'), normal.get('scaleY')), ('2.25', '2.25'))
        self.assertEqual((unrestricted.get('scaleX'), unrestricted.get('scaleY')), ('3', '3'))
        icon=unrestricted.find("Image[@name='Unrestricted SVG raster']")
        self.assertEqual(icon.get('assetId'),IMAGE_IDS['unrestricted'])
        self.assertEqual(unrestricted.findall('Shape'),[])
        for sign in (normal,unrestricted):
            binding=sign.find("DataBindContext[@propertyKey='18']")
            self.assertEqual(binding.get('sourcePathIds'),f"1:1-{IDS['fusedSpeedLimit']}")
        approved=ET.parse(ROOT/'designs/model-y-juniper-stealth-grey/scene.rml').getroot()
        self.assertIsNotNone(approved.find(".//Node[@name='Unrestricted speed limit']/Image[@name='Unrestricted SVG raster']"))

    def test_speed_readouts_keep_the_approved_optical_alignment(self):
        speed=self.scene.find(".//Text[@name='Current speed']")
        limit=self.scene.find(".//Node[@name='Known speed limit']")
        cruise=self.scene.find(".//Node[@name='Cruise anchor']")
        self.assertEqual((speed.get('x'),speed.get('y')),('-119','23'))
        self.assertEqual(limit.get('y'),'181')
        self.assertEqual(cruise.get('y'),'174.5')

    def test_generated_source_is_reproducible(self):
        ET.indent(self.scene, space='  ')
        self.assertEqual((ROOT/'scene.rml').read_text(encoding='utf-8'),
                         ET.tostring(self.scene, encoding='unicode') + '\n')

    def test_no_vehicle_transition_or_intermediate_assets_are_shipped(self):
        main = self.scene.find("Artboard[@name='Newhaven']")
        animated_ids={n.get('id') for n in main.iter() if n.get('id')}
        self.assertTrue(all(obj.get('objectId') in animated_ids for obj in main.iter('KeyedObject')))
        self.assertEqual(list(self.scene.iter('ListenerViewModelChange')),[])
        from vehicle_angles import POSE_ASSETS
        self.assertEqual(len(list(self.scene.iter('ImageAsset'))),len(ASSETS)+len(POSE_ASSETS))
        self.assertFalse(any('turntable/' in a.get('file','') for a in self.scene.iter('ImageAsset')))
        self.assertFalse((ROOT/'assets/turntable').exists())
        self.assertFalse((ROOT/'prepare_turntable.py').exists())

    def test_departure_cues_move_and_fade_over_four_tenths_of_a_second(self):
        for label,offset in (('Forward',-40),('Reverse',40)):
            animation=self.scene.find(f".//LinearAnimation[@name='{label} direction departing']")
            self.assertEqual((animation.get('duration'),animation.get('fps')),('24','60'))
            for key,end in (('18',0),('14',offset)):
                frames=animation.findall(f"KeyedObject/KeyedProperty[@propertyKey='{key}']/KeyFrameDouble")
                self.assertEqual([int(f.get('frame')) for f in frames],[0,24])
                self.assertEqual(float(frames[-1].get('value')),end)

    def test_departure_cues_clear_the_chase_vehicle(self):
        from myj_projection import CONTACT_Y
        forward=self.scene.find(".//Node[@name='Forward stopped direction']")
        reverse=self.scene.find(".//Node[@name='Reverse stopped direction']")
        self.assertEqual(float(forward.get('y')),200)
        self.assertGreater(float(reverse.get('y')),CONTACT_Y+20)
        for cue in (forward,reverse):
            self.assertEqual(float(cue.get('x')),400)
            self.assertIsNone(cue.find("DataBindContext[@propertyKey='13']"))

    def test_battery_warning_color_uses_displayed_percentage_boundary(self):
        from generate import BATTERY
        for remaining,expected in ((0,0),(18.2,20),(18.96,21),(41.76,51)):
            percent=eval(BATTERY,{'__builtins__':{}},dict(fullPackEnergy=79,
                         energyBuffer=3,nominalEnergyRemaining=remaining,
                         min=min,max=max,round=round,floor=math.floor))
            self.assertEqual(percent,expected)
            self.assertEqual(min(1,max(0,21-percent)),int(percent<=20))
        for name in ('Battery charge','Phone charge'):
            ink=self.scene.find(f".//Shape[@name='{name}']/Fill/SolidColor")
            self.assertEqual({b.get('propertyKey') for b in ink}, {'118','136','210'})

    def test_static_vehicles_switch_directly_from_gear(self):
        for name,formula in (('Park front three-quarter vehicle','Park vehicle visible'),
                             ('Driving ego vehicle','Driving vehicle visible')):
            image=self.scene.find(f".//Image[@name='{name}']")
            if name=='Driving ego vehicle':
                image=self.scene.find(".//Node[@name='Driving ego vehicle view selector']")
            binding=image.find('DataBindContext')
            self.assertEqual(binding.get('propertyKey'),'18')
            converter=self.scene.find(f"DataConverterFormula[@id='{binding.get('converterId')}']")
            self.assertEqual(converter.get('name'),formula)
        park=self.scene.find(".//Image[@name='Park front three-quarter vehicle']")
        self.assertEqual((park.get('x'),park.get('y'),park.get('originY')),('400','384','1'))

    def test_park_hides_the_whole_speed_and_power_cluster(self):
        cluster = self.scene.find(".//Node[@name='Speed and power']")
        binding = cluster.find('DataBindContext')
        self.assertEqual(binding.get('propertyKey'),'18')
        converter = self.scene.find(f"DataConverterFormula[@id='{binding.get('converterId')}']")
        self.assertEqual(converter.get('name'),'Instruments outside Park')
        self.assertIsNotNone(cluster.find("Text[@name='Current speed']"))
        power=self.scene.find(".//NestedArtboardLeaf[@name='Footer power and regeneration']")
        self.assertIsNotNone(power.find("DataBindContext[@propertyKey='18']"))

    def test_road_switches_immediately_but_retains_speed_driven_motion(self):
        road = self.scene.find(".//NestedArtboard[@name='Speed driven road']")
        self.assertIsNotNone(road.find("DataBindContext[@propertyKey='18']"))
        playback=road.find('NestedSimpleAnimation')
        self.assertEqual(playback.get('isPlaying'),'true')
        self.assertEqual(playback.get('animationId'),'4:3')
        self.assertIsNotNone(playback.find("DataBindContext[@propertyKey='199']"))
        self.assertIsNotNone(self.scene.find(".//LinearAnimation[@name='One 12 metre road cycle']"))

    def test_road_rate_matches_twelve_metre_firmware_cycle(self):
        def rate(speed,gear=4,imperial=False):
            return eval(ROAD_RATE,{'__builtins__':{}},dict(egoSpeed=speed,gear=gear,
                        isImperial=imperial,max=max,min=min,sqrt=math.sqrt,pow=pow))
        self.assertEqual(rate(0),0)
        self.assertAlmostEqual(rate(43.2),1)
        self.assertAlmostEqual(rate(86.4),2)
        self.assertAlmostEqual(rate(43.2,2),-1)
        self.assertAlmostEqual(rate(60,imperial=True),rate(96.56064))
        for gear in (0,1,3):
            self.assertEqual(rate(100,gear),0)

    def test_lane_motion_preserves_straight_boundaries_and_tapers(self):
        road=self.scene.find("Artboard[@name='Road motion']")
        animation=road.find('LinearAnimation')
        self.assertEqual(animation.get('fps'),'60')
        from road_projection_cache import ROWS
        self.assertEqual(len(road.findall('.//Shape')),6*ROWS+2)
        clock=road.find("Node[@name='Road phase clock']")
        self.assertEqual(animation.find('KeyedObject').get('objectId'),clock.get('id'))
        keys=animation.findall("KeyedObject/KeyedProperty[@propertyKey='13']/KeyFrameDouble")
        self.assertEqual([(k.get('frame'),k.get('value')) for k in keys],[('0','0'),('60','1')])
        for stroke in road.iter('Stroke'):
            binding=stroke.find("DataBindContext[@propertyKey='47']")
            self.assertIsNotNone(binding)
            self.assertEqual(stroke.get('cap'),'round')
        from road_projection_cache import dash_y,Y_TOP,Y_BOTTOM
        self.assertAlmostEqual(float(road.get('height')),Y_BOTTOM)
        driving=self.scene.find(".//LayoutComponent[@name='Driving region 80 percent']")
        self.assertEqual(driving.get('clip'),'false')
        for shape in road.iter('Shape'):
            vertices=shape.findall('PointsPath/StraightVertex')
            if shape.find('Stroke') is None:
                self.assertEqual(len(vertices),4)
                self.assertEqual([float(v.get('y')) for v in vertices],[Y_TOP,Y_BOTTOM,Y_BOTTOM,Y_TOP])
                gradient=shape.find('Fill/LinearGradient')
            else:
                self.assertEqual(len(vertices),2)
                row=int(shape.get('name').split()[-1])
                for end,vertex in enumerate(vertices):
                    self.assertAlmostEqual(float(vertex.get('y')),dash_y(row,end))
                gradient=shape.find('Stroke/LinearGradient')
            self.assertEqual(float(gradient.get('startY')),Y_TOP)
            self.assertEqual(float(gradient.get('endY')),Y_BOTTOM)
            stops={float(stop.get('position')):stop.get('colorValue')[:2] for stop in gradient}
            self.assertEqual([stops[t] for t in (0,.25,.88,1)],['00','FF','FF','00'])

    def test_lane_boundaries_share_y_bindings_and_draw_behind_cars(self):
        road=self.scene.find("Artboard[@name='Road motion']")
        groups=[road.find(f"Node[@name='{name} lanes']")
                for name in ('Neutral','Assist','left warning','right warning')]
        from road_projection_cache import ROWS
        for row in range(ROWS):
            shapes=[s for group in groups for s in group.findall('Shape') if s.get('name').endswith(f' {row}')]
            self.assertEqual(len(shapes),6)
            profiles=[tuple(b.get('sourcePathIds') for b in shape.findall(
                "PointsPath/StraightVertex/DataBindContext[@propertyKey='25']")) for shape in shapes]
            self.assertEqual(len(profiles[0]),2)
            self.assertTrue(all(p==profiles[0] for p in profiles))
        native=self.scene.find(".//Node[@name='Native 800 pixel scene']")
        self.assertEqual(native[-1].get('name'),'Speed driven road')

    def test_road_ignores_steering_but_retains_speed_phase(self):
        self.assertEqual(IDS['egoSteeringAngle'],'1:38')
        self.assertEqual(IDS['_roadPhase'],'1:39')
        for scene in (self.scene,Scene(VEHICLES[1]).build()):
            road=scene.find("Artboard[@name='Road motion']")
            self.assertNotIn('_roadBend',ET.tostring(scene,encoding='unicode'))
            self.assertFalse(any(b.get('sourcePathIds')==f"1:1-{IDS['egoSteeringAngle']}"
                                 for b in road.iter('DataBindContext')))
            clock=road.find("Node[@name='Road phase clock']/DataBindContext")
            self.assertEqual(clock.get('sourcePathIds'),f"1:1-{IDS['_roadPhase']}")
            self.assertEqual(clock.get('direction'),'true')

    def test_road_vertices_follow_the_shared_projection(self):
        road=self.scene.find("Artboard[@name='Road motion']")
        for shape in road.iter('Shape'):
            vertices=shape.findall('PointsPath/StraightVertex')
            for vertex in vertices:
                self.assertEqual(vertex.get('radius'),'0')
            bound=[{b.get('propertyKey') for b in v.findall('DataBindContext')} for v in vertices]
            self.assertEqual(bound,[{'24','25'}]*2 if shape.find('Stroke') is not None else
                             [{'24','25'},set(),set(),{'24','25'}])

    def test_rejected_motion_interpolation_is_not_shipped(self):
        motion = [a for a in self.scene.iter('ImageAsset') if '/motion/' in a.get('file','')]
        self.assertEqual(motion,[])

    def test_projected_blind_spots_have_no_fabricated_relative_motion(self):
        main=self.scene.find("Artboard[@name='Newhaven']")
        from myj_projection import ADJACENT_CONTACT_Y, CONTACT_Y
        self.assertGreater(ADJACENT_CONTACT_Y, CONTACT_Y)
        for side in ('left','right'):
            self.assertIsNone(main.find(f"StateMachine/StateMachineLayer[@name='{side} independent car motion']"))
            arrival=main.find(f".//Node[@name='{side} blind spot arrival']")
            self.assertEqual((arrival.get('x'),arrival.get('y')),('0','0'))
            for state in ('hidden','visible','exiting'):
                animation=main.find(f"LinearAnimation[@name='{side} arrival {state}']")
                self.assertEqual({p.get('propertyKey') for p in animation.iter('KeyedProperty')},{'18'})
            placement=arrival.find(f".//Node[@name='{side} projected lane placement']")
            self.assertIsNotNone(placement.find(f"Node[@name='{side} attached tire and chassis occlusion']"))
        ground=main.find(".//Node[@name='Driving tire and chassis contact']")
        self.assertIsNotNone(ground.find("DataBindContext[@propertyKey='18']"))

    def test_outer_boundaries_follow_each_sides_blind_spot_visibility(self):
        road=self.scene.find("Artboard[@name='Road motion']")
        for side in ('left','right'):
            boundary=road.find(f".//Node[@name='{side} occupied outer boundary']")
            self.assertEqual(len(boundary.findall('Shape')),1)
            vertices=boundary.findall('Shape/PointsPath/StraightVertex')
            bindings=[b for vertex in vertices for b in vertex.findall('DataBindContext')]
            self.assertEqual({b.get('sourcePathIds') for b in bindings},
                             {f"1:1-{IDS['_'+side+'BoundaryReveal']}"})
            binding=boundary.find("DataBindContext[@propertyKey='18']")
            self.assertEqual(binding.get('sourcePathIds'),f"1:1-{IDS[side+'BlindSpot']}")
            expression=FORMULAS[side+' Occupied']
            for occupied,monitor,blinker,gear,expected in (
                (0,True,0,4,0),(1,True,0,4,1),(1,False,0,4,0),
                (1,False,2,4,1),(1,True,0,1,0)):
                values=dict(min=min,max=max,sqrt=math.sqrt,pow=pow,gear=gear,alwaysOnBlindSpotMonitor=monitor)
                values.update({side+'BlindSpot':occupied,side+'Blinker':blinker})
                self.assertEqual(eval(expression,{'__builtins__':{}},values),expected)

    def test_adjacent_body_centers_are_mirrored_in_their_lanes(self):
        from myj_projection import (ADJACENT_CONTACT_Y,ADJACENT_MID_Y,ADJACENT_SPRITE_FOOT,
                                    ADJACENT_BODY_CENTER_X,ADJACENT_BODY_HEIGHT)
        from road_projection_cache import lane_width
        native=self.scene.find(".//Node[@name='Native 800 pixel scene']")
        centers=[]
        for side,sign in (('left',-1),('right',1)):
            car=native.find(f"Node[@name='{side} blind spot']")
            placement=car.find(f".//Node[@name='{side} projected lane placement']")
            scale=float(placement.get('scaleX'))
            center=float(car.get('x'))+float(placement.get('x'))+ADJACENT_BODY_CENTER_X*scale
            self.assertAlmostEqual(center,400+sign*1.05*lane_width(ADJACENT_MID_Y))
            scale_y=float(placement.get('scaleY'))
            self.assertEqual(abs(scale),scale_y)
            self.assertEqual(float(placement.get('rotation','0')),0)
            y=float(car.get('y'))+float(placement.get('y'))+ADJACENT_SPRITE_FOOT*scale_y
            self.assertAlmostEqual(y,ADJACENT_CONTACT_Y)
            self.assertAlmostEqual(ADJACENT_BODY_HEIGHT*scale_y,89.5)
            centers.append(center)
            self.assertEqual(math.copysign(1,scale),-sign)
            self.assertEqual(float(placement.find('Node').get('scaleX','1')),1)
        self.assertAlmostEqual(sum(centers),800)

    def test_vehicle_anchors_do_not_shift_with_steering(self):
        native=self.scene.find(".//Node[@name='Native 800 pixel scene']")
        for side in ('left','right'):
            car=native.find(f"Node[@name='{side} blind spot']")
            self.assertIsNone(car.find("DataBindContext[@propertyKey='13']"))
            placement=car.find(f".//Node[@name='{side} projected lane placement']")
            self.assertIsNone(placement.find("DataBindContext[@propertyKey='13']"))
            for image in car.iter('Image'):
                self.assertIsNone(image.find("DataBindContext[@propertyKey='15']"))
                self.assertEqual(image.get('rotation'),'0')
        road=native.find("NestedArtboard[@name='Speed driven road']")
        self.assertIsNone(road.find("DataBindContext[@propertyKey='13']"))
        ego=native.find("Node[@name='Driving ego vehicle view selector']")
        self.assertEqual(len(ego.findall('Solo/Image')),3)
        for image in ego.findall('Solo/Image'):
            self.assertIsNone(image.find("DataBindContext[@propertyKey='15']"))

    def test_vehicle_shadows_and_lane_centers_stay_mirrored(self):
        from myj_projection import adjacent_lane_x,ADJACENT_MID_Y
        from road_projection_cache import lane_width
        self.assertAlmostEqual(adjacent_lane_x(-1)+adjacent_lane_x(1),800)
        self.assertAlmostEqual(adjacent_lane_x(1)-adjacent_lane_x(-1),
                               2*1.05*lane_width(ADJACENT_MID_Y))
        native=self.scene.find(".//Node[@name='Native 800 pixel scene']")
        shadows=[n for n in native.iter('Node') if n.get('name')=='Driving tire and chassis contact'
                 or 'attached tire and chassis occlusion' in n.get('name','')]
        self.assertEqual(len(shadows),3)
        for shadow in shadows:
            self.assertEqual(float(shadow.get('rotation','0')),0)
            self.assertIsNone(shadow.find("DataBindContext[@propertyKey='15']"))
        selectors=[n for n in native.iter('Node') if n.get('name','').endswith(' view selector')]
        self.assertEqual(len(selectors),1)
        for selector in selectors:
            images=selector.findall('Solo/Image')
            self.assertEqual(len(images),3)
            for image in images:
                self.assertEqual(float(image.get('rotation','0')),0)
                self.assertIsNone(image.find("DataBindContext[@propertyKey='15']"))
                self.assertIsNone(image.find("DataBindContext[@propertyKey='18']"))
        ego=native.find("Node[@name='Driving ego vehicle view selector']")
        positive=ego.find("Solo/Image[@name='Driving ego vehicle actual angle 1']")
        negative=ego.find("Solo/Image[@name='Driving ego vehicle actual angle -1']")
        self.assertLess(float(positive.get('scaleX')),0)
        self.assertGreater(float(negative.get('scaleX')),0)
        from vehicle_angles import EGO_BODY_HEIGHT,ASSET_DIR
        geometry=json.loads((ROOT/ASSET_DIR/'geometry.json').read_text())['ego_reference']
        (_,height),box,_=geometry
        self.assertEqual(EGO_BODY_HEIGHT,875)
        for image in (positive,negative):
            scale=float(image.get('scaleY'))
            self.assertAlmostEqual((box[3]-box[1])*scale,EGO_BODY_HEIGHT)
            self.assertAlmostEqual(float(image.get('y'))+(box[3]-1-height/2)*scale,403.5)
            self.assertAlmostEqual(abs(float(image.get('scaleX'))),scale)


    def test_blind_spot_cars_have_no_road_phase_vibration(self):
        native=self.scene.find(".//Node[@name='Native 800 pixel scene']")
        self.assertIsNone(native.find(".//Node[@name='Ground anchored tire pressure']"))
        ego=native.find("Node[@name='Driving ego vehicle view selector']")
        self.assertIsNone(ego.find("DataBindContext[@propertyKey='14']"))
        for side in ('left','right'):
            self.assertIsNone(native.find(f".//Node[@name='{side} road vibration']"))
            placement=native.find(f".//Node[@name='{side} projected lane placement']")
            for color in ('red','grey'):
                sprite=placement.find(f"Image[@name='{side} {color} vehicle']")
                self.assertIsNotNone(sprite)
                self.assertIsNone(sprite.find("DataBindContext[@propertyKey='14']"))
            car=native.find(f"Node[@name='{side} blind spot']")
            self.assertFalse(any(b.get('sourcePathIds')==f"1:1-{IDS['_roadPhase']}" for b in car.iter('DataBindContext')))

    def test_outer_boundary_reveal_advances_from_foreground_to_horizon(self):
        from road_projection_cache import Y_TOP,Y_BOTTOM
        reveal=self.scene.find("DataConverterFormula[@name='Solid outer boundary reveal Y']")
        constants=[float(token.get('operationValue')) for token in reveal.iter('FormulaTokenValue')]
        self.assertEqual(constants,[Y_BOTTOM,Y_BOTTOM-Y_TOP])
        for side in ('left','right'):
            clock=self.scene.find(f".//Node[@name='{side} outer boundary reveal clock']")
            self.assertEqual(clock[-1].get('sourcePathIds'),f"1:1-{IDS['_'+side+'BoundaryReveal']}")
            self.assertEqual(clock[-1].get('direction'),'true')
            timing=self.scene.find(f"DataConverterInterpolator[@name='{side} outer boundary reveal timing']")
            self.assertEqual(float(timing.get('duration')),.45)
            boundary=self.scene.find(f".//Node[@name='{side} occupied outer boundary']")
            bindings=boundary.findall("Shape/PointsPath/StraightVertex/DataBindContext[@propertyKey='25']")
            self.assertEqual([b.get('converterId') for b in bindings],[reveal.get('id')]*2)

    def test_pose_selection_is_exclusive_above_50_degrees_with_zero_crossfade(self):
        from vehicle_angles import select_pose
        main=self.scene.find("Artboard[@name='Newhaven']")
        solos=[s for s in main.iter('Solo') if s.get('name','').endswith(' exclusive poses')]
        self.assertEqual(len(solos),1)
        layers=[l for l in main.findall('StateMachine/StateMachineLayer')
                if l.get('name','').endswith(' exclusive pose')]
        self.assertEqual(len(layers),1)
        animations={a.get('id'):a for a in main.findall('LinearAnimation')}
        operators={'greaterThanOrEqual':lambda x,y:x>=y,'greaterThan':lambda x,y:x>y,
                   'lessThanOrEqual':lambda x,y:x<=y,'lessThan':lambda x,y:x<y}
        all_pose_ids={im.get('id') for solo in solos for im in solo.findall('Image')}
        for solo in solos:
            self.assertEqual(len(solo.findall('Image')),3)
            self.assertIn(solo.get('activeComponentId'),{im.get('id') for im in solo.findall('Image')})
            self.assertTrue(all(im.find("DataBindContext[@propertyKey='18']") is None for im in solo.findall('Image')))
        for layer in layers:
            states=layer.findall('AnimationState')
            pose={state.get('id'):int(animations[state.get('animationId')].get('name').split()[-1]) for state in states}
            for state in states:
                animation=animations[state.get('animationId')]
                prop=animation.find('KeyedObject/KeyedProperty')
                self.assertEqual(prop.get('propertyKey'),'296')
                self.assertIn(prop.find('KeyFrameId').get('value'),all_pose_ids)
                for bend in (-90,-50.001,-50,-49.999,0,49.999,50,50.001,90):
                    targets=[]
                    for transition in state.findall('StateTransition'):
                        self.assertEqual(float(transition.get('duration')),0)
                        conditions=transition.findall('TransitionViewModelCondition')
                        if all(operators[c.get('opValue')](bend,float(c.find('TransitionValueNumberComparator').get('value'))) for c in conditions):
                            targets.append(pose[transition.get('stateToId')])
                    self.assertLessEqual(len(targets),1)
                    current=pose[state.get('id')]
                    self.assertEqual(targets[0] if targets else current,select_pose(current,bend))
        pose=0
        for bend,expected in ((49,0),(50,0),(50.001,1),(60,1),(50,0),(-50,0),(-50.001,-1),(-60,-1),(-50,0),(90,1),(-90,-1)):
            pose=select_pose(pose,bend)
            self.assertEqual(pose,expected)

    def test_blind_spots_use_fixed_mirrored_inward_sprites(self):
        assets={a.get('id'):a.get('file') for a in self.scene.findall('ImageAsset')}
        for side,mirror in (('left',1),('right',-1)):
            placement=self.scene.find(f".//Node[@name='{side} projected lane placement']")
            self.assertEqual(math.copysign(1,float(placement.get('scaleX'))),mirror)
            self.assertIsNone(placement.find('.//Solo'))
            for color in ('grey','red'):
                sprite=placement.find(f"Image[@name='{side} {color} vehicle']")
                self.assertTrue(assets[sprite.get('assetId')].endswith(f'/view-angles/{color}-rear-hood.png'))
                self.assertIsNotNone(sprite.find("DataBindContext[@propertyKey='18']"))
                self.assertEqual(float(sprite.get('rotation','0')),0)


if __name__ == '__main__':
    unittest.main()
