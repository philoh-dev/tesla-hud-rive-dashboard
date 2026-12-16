"""Telemetry-colored LED accent along the footer's lower edge."""

# Keep the private IDs stable across approved and generated dashboards.
INTERNALS = (
    ('_footerSourceRed', 0), ('_footerSourceGreen', 0), ('_footerSourceBlue', 0),
    ('_footerEnabled', 0), ('_footerBase', 0), ('_footerAmount', 0),
    ('_footerRed', 0), ('_footerGreen', 0), ('_footerBlue', 0),
    ('_footerLuminance', 0), ('_footerInk', 255),
)
IDS = {name: f'11:{index}' for index, (name, _) in enumerate(INTERNALS, 1)}


def apply_ambient_footer(scene, document):
    """Apply the same live accent to generated and approved RML sources."""
    main = document.find("Artboard[@name='Newhaven']")
    footer = main.find(".//LayoutComponent[@name='Invisible status region 20 percent']")
    model = document.find('ViewModel')
    instance = model.find('ViewModelInstance')
    for name, value in INTERNALS:
        if model.find(f"ViewModelPropertyNumber[@id='{IDS[name]}']") is None:
            scene.el(model, 'ViewModelPropertyNumber', name=name, id=IDS[name])
            scene.el(instance, 'ViewModelInstanceNumber', propertyValue=value,
                     viewModelPropertyId=IDS[name])

    # Strip the previous full-height tint and its converters on repeat builds.
    for child in list(main):
        if child.tag == 'Node' and child.get('name') == 'Ambient footer computation':
            main.remove(child)
    for converter in list(document):
        if converter.tag.startswith('DataConverter') and converter.get('name', '').startswith('Footer '):
            document.remove(converter)
    for fill in list(footer.findall("Fill[@name='Ambient footer background']")):
        footer.remove(fill)
    for child in list(footer):
        if child.tag == 'LayoutComponent' and child.get('name') in ('Footer LED glow', 'Footer LED core'):
            footer.remove(child)
    color_field = footer.find("LayoutComponent[@name='Footer color field']")
    if color_field is None:
        color_field = scene.layout(footer, 'Footer color field', width=100,
                                   height=104, widthUnitsValue='percent',
                                   positionTypeValue='absolute', positionLeft=0,
                                   positionLeftUnitsValue='percent', positionBottom=0,
                                   positionBottomUnitsValue='points')
        footer.remove(color_field)
        footer.insert(1, color_field)
    for fill in list(color_field.findall('Fill')):
        color_field.remove(fill)
    for child in list(color_field):
        if child.tag == 'LayoutComponent' and child.get('name') in ('Footer LED glow', 'Footer LED core'):
            color_field.remove(child)
    for child in list(footer):
        if child.tag == 'LayoutComponent' and child is not color_field:
            footer.remove(child)
            color_field.append(child)

    # Drive's power rail covers the bottom 14.4 px of the gradient, exposing
    # only its narrow LED edge. Park hides that rail, so give Park the same
    # neutral backing without showing a power/regen reading.
    for child in list(color_field):
        if child.tag == 'LayoutComponent' and child.get('name') == 'Park LED rail backing':
            color_field.remove(child)
    park_rail = scene.layout(color_field, 'Park LED rail backing', width=100,
                             height=14.4, widthUnitsValue='percent',
                             positionTypeValue='absolute', positionLeft=0,
                             positionLeftUnitsValue='percent', positionBottom=0,
                             positionBottomUnitsValue='points')
    rail_color = scene.el(scene.el(park_rail, 'Fill', name='Park rail paint'),
                          'SolidColor', colorValue='FF2B3236')
    for key, dark, light in ((118, 43, 236), (136, 50, 240), (210, 54, 241)):
        value = scene.formula(f'Footer Park rail color {key}',
                              f'{light}+({dark}-{light})*input')
        typed = scene.chain(f'Footer Park rail theme {key}', '2:3', value)
        scene.bind(rail_color, 'darkMode', key, typed)
    scene.opacity(park_rail, 'gear', '1-min(1,(input-1)*(input-1))',
                  'Footer Park LED rail visible')
    color_field.remove(park_rail)
    power_slot = color_field.find("LayoutComponent[@name='Bottom power bar slot']")
    color_field.insert(list(color_field).index(power_slot), park_rail)

    helpers = scene.node(main, 'Ambient footer computation', opacity=0)
    source_shape = scene.el(helpers, 'Shape', name='Ambient color sample', id=scene.ident())
    scene.el(source_shape, 'Rectangle', width=1, height=1)
    source = scene.el(scene.el(source_shape, 'Fill'), 'SolidColor', colorValue='FF000000')
    scene.bind(source, 'ambientLightingColor', 37)
    for key, name in ((118, '_footerSourceRed'), (136, '_footerSourceGreen'),
                      (210, '_footerSourceBlue')):
        scene.bind(source, name, key).set('direction', 'true')

    def relay(name, source_name, converter=None):
        node = scene.node(helpers, name)
        scene.bind(node, source_name, 13, converter)
        scene.bind(node, name, 13).set('direction', 'true')

    relay('_footerEnabled', 'ambientLightingAvailable', '2:3')
    base = scene.formula('Footer theme background', '255*(1-input)')
    relay('_footerBase', 'darkMode', scene.chain('Footer theme numeric', '2:3', base))

    # This fill renders behind the widgets. A faint 32 px halo builds toward
    # the sharp LED line above the power rail; upper labels stay on the base.
    gradient = scene.el(scene.el(color_field, 'Fill', name='Ambient LED backing'),
                        'LinearGradient', name='LED rise',
                        startX=0, startY=0, endX=0, endY=104)
    stops = [scene.el(gradient, 'GradientStop', position=position,
                      colorValue='FF000000')
             for position in (0, .54, .64, .73, .79, .80, .85, 1)]

    def composite(dark_strength, light_strength):
        strength = f'_footerEnabled*({light_strength}+({dark_strength}-{light_strength})*darkMode)'
        return f'round(input*({strength})+_footerBase*(1-({strength})))'

    for key, source_name in ((118, '_footerSourceRed'), (136, '_footerSourceGreen'),
                             (210, '_footerSourceBlue')):
        for stop in stops[:2]:
            scene.bind(stop, '_footerBase', key)
        scene.bind(stops[2], source_name, key,
                   scene.formula('Footer LED halo upper', composite(.06, .025)))
        scene.bind(stops[3], source_name, key,
                   scene.formula('Footer LED halo middle', composite(.14, .055)))
        scene.bind(stops[4], source_name, key,
                   scene.formula('Footer LED halo lower', composite(.34, .14)))
        for stop in stops[5:]:
            scene.bind(stop, source_name, key,
                       scene.formula('Footer LED bright core', composite(.88, .68)))

    # Font colors are fixed by theme, independent of the configured LED hue.
    ink = scene.chain('Footer theme ink', '2:3',
                      scene.formula('Footer theme ink channel', '255*input'))
    for style in footer.iter('TextStylePaint'):
        style.set('fontAssetId', '2:902')
        style.set('styleName', 'Medium')
        for stroke in list(style.findall("Stroke[@name='Footer text outline']")):
            style.remove(stroke)
        for color in style.iter('SolidColor'):
            for binding in list(color):
                if binding.tag == 'DataBindContext' and binding.get('propertyKey') in ('37', '118', '136', '210'):
                    color.remove(binding)
            color.set('colorValue', 'FFFFFFFF')
            for key in (118, 136, 210):
                scene.bind(color, 'darkMode', key, ink)
