"""Responsive two-thirds road and one-third metrics driving layout."""
import ast


def apply_split_layout(scene, document):
    main = document.find("Artboard[@name='Newhaven']")
    driving = main.find(".//LayoutComponent[@name='Driving region 80 percent']")
    road_pane = driving.find("LayoutComponent[@name='Road scene pane']")
    already_split = road_pane is not None
    if already_split:
        road_pane.set('width', '66.6666667')
        road_pane.set('clip', 'true')
        driving.find("LayoutComponent[@name='Metrics pane']").set('width', '33.3333333')
    left = driving.find(".//LayoutComponent[@name='Left edge']")
    if left is None:
        raise ValueError('Missing speed layout')
    # Keep the speed elements in the existing left-edge coordinate system.
    # An absolute layout wrapper shifts them by the full metrics-pane width.
    anchor = left.find("LayoutComponent[@name='Speed cluster anchor']")
    if anchor is not None:
        for node in list(anchor):
            if node.tag == 'Node':
                anchor.remove(node)
                left.append(node)
        left.remove(anchor)

    # Keep the existing source and newly generated variants in sync.
    speed = left.find(".//Text[@name='Current speed']")
    speed_group = next(node for node in left.iter('Node') if speed in node)
    speed_group.set('scaleX', '2.8')
    speed_group.set('scaleY', '2.8')
    # Anchor every speed length at the previous two-digit position.
    speed_group.set('x', '242')
    # The visual cluster was centered within the 85%-high driving region.
    # Shift it to the full artboard midpoint, including the footer height.
    speed_group.set('y', '-143')
    for label, visible in (('km/h', '1-input'), ('mph', 'input')):
        digits = left.find(f".//Text[@name='Current speed{' mph' if label == 'mph' else ''}']")
        # A fixed right edge keeps the two-digit placement while allowing a
        # third digit to grow leftward at the original font size.
        digits.set('x', '-119')
        digits.set('width', '240')
        digits.set('alignValue', 'right')
        digits.find('TextStylePaint').set('letterSpacing', '-4')
        digits.find("TextValueRun[@name='Inline unit']").set('text', '')
        name = f'Fixed speed unit {label}'
        unit = speed_group.find(f"Text[@name='{name}']")
        if unit is None:
            unit = scene.text(speed_group, name, label, 123, 93, 65, 30, 21.25,
                              'FFB8C1C5')
            scene.opacity(unit, 'isImperial', visible, f'{label} fixed unit')
        unit.set('x', '123')
    center_formula = next((converter for converter in document.findall('DataConverterFormula')
                           if converter.get('name') == 'Speed center by digit count'), None)
    if center_formula is not None:
        center_id = center_formula.get('id')
        center_formula.clear()
        center_formula.set('id', center_id)
        center_formula.set('name', 'Speed center by digit count')
        scene.tokens(center_formula, ast.parse('242', mode='eval').body)
    else:
        center_id = scene.formula('Speed center by digit count', '242')
    if speed_group.find("DataBindContext[@propertyKey='13']") is None:
        scene.bind(speed_group, 'egoSpeed', 13, center_id)
    for node in left.iter('Node'):
        if node.get('name', '').startswith('Autopilot above '):
            node.set('y', '35')
            node.set('scaleX', '1.65')
            node.set('scaleY', '1.65')
    badge_gate = left.find("Node[@name='Autopilot outside Park']")
    if badge_gate is None:
        badges = [node for node in left.findall('Node')
                  if node.get('name', '').startswith('Autopilot above ')]
        if badges:
            badge_gate = scene.node(left, 'Autopilot outside Park')
            scene.opacity(badge_gate, 'gear', 'min(1,(input-1)*(input-1))',
                          'Autopilot hidden in Park')
            left.remove(badge_gate)
            left.insert(list(left).index(badges[0]), badge_gate)
            for badge in badges:
                left.remove(badge)
                badge_gate.append(badge)
        else:
            footer_icon = main.find(".//Node[@name='Autopilot anchor']")
            if footer_icon is not None and footer_icon.find("DataBindContext[@propertyKey='18']") is None:
                scene.opacity(footer_icon, 'gear', 'min(1,(input-1)*(input-1))',
                              'Autopilot hidden in Park')
    # Keep the badge above the fixed unit, with the same left edge. Its old
    # width-dependent formula would move it as the speed changes.
    for converter in document.findall("DataConverterFormula"):
        name = converter.get('name', '')
        if name.startswith('Autopilot ') and (name.endswith(' unit center') or
                                               name.endswith(' unit center responsive')):
            converter_id = converter.get('id')
            converter.clear()
            converter.set('id', converter_id)
            converter.set('name', name if name.endswith(' responsive') else name + ' responsive')
            scene.tokens(converter, ast.parse('641', mode='eval').body)

    road_center = driving.find(".//LayoutComponent[@name='Road center']")
    road_artwork = road_center.find("Node[@name='Native 800 pixel scene']")
    if road_artwork is None:
        road_artwork = road_center.find("Node[@id='0:134']")
    if road_artwork is None:
        raise ValueError('Missing road scene artwork')
    # Preserve the native scene's center (x = 400) while zooming all cars and
    # markings together. The pane clips the extended lane lines at its edge.
    road_artwork.set('x', '-960')
    road_artwork.set('y', '-105')
    road_artwork.set('scaleX', '2.4')
    road_artwork.set('scaleY', '2.4')
    # Match the speed-limit sign's top inset. The artwork's 2.4x scale means
    # 26 local units move the arrow about 62 px in the 1080px layout.
    for arrow_id in ('0:177', '0:187'):
        arrow = road_artwork.find(f"Node[@id='{arrow_id}']")
        if arrow is not None:
            arrow.set('y', '91')

    right = driving.find(".//LayoutComponent[@name='Right edge']")
    right.find('LayoutComponentStyle').set('layoutAlignmentType', 'topRight')
    limit_anchor = right.find("LayoutComponent[@name='Speed limit anchor']")
    limit_anchor.set('x', '0')
    for node in limit_anchor.findall('Node'):
        if node.get('id') == '0:207':
            node.set('y', '174.5')
            if node.find("DataBindContext[@propertyKey='18']") is None:
                scene.opacity(node, 'gear', 'min(1,(input-1)*(input-1))',
                              'Cruise hidden in Park')
        elif node.get('name') == 'Known speed limit' or node.get('id') == '0:223':
            node.set('y', '181')
            node.set('scaleX', '2.25')
            node.set('scaleY', '2.25')
            face = node.find('Shape/Ellipse')
            face.set('width', '81')
            face.set('height', '81')
        elif node.get('name') == 'Unrestricted speed limit':
            node.set('y', '181')
            node.set('scaleX', '3')
            node.set('scaleY', '3')
    left.set('height', '0')
    left.find('LayoutComponentStyle').set('layoutHeightScaleType', 'fill')

    if already_split:
        metrics = driving.find("LayoutComponent[@name='Metrics pane']")
        metrics.remove(right)
        metrics.insert(1, right)
        center_park_artwork(scene, driving, road_artwork)
        return

    center = driving.find("LayoutComponent[@name='Road center']")
    right = driving.find("LayoutComponent[@name='Right edge']")
    if any(item is None for item in (left, center, right)):
        raise ValueError('Expected three-column driving scene')
    for item in (left, center, right):
        driving.remove(item)

    road_pane = scene.layout(driving, 'Road scene pane', width=66.6666667,
                             fill_h=True, widthUnitsValue='percent',
                             flexDirectionValue='row')
    road_pane.set('clip', 'true')
    scene.layout(road_pane, 'Road left spacer', fill_w=True, fill_h=True,
                 flexBasis=0, flexBasisUnitsValue='points')
    road_pane.append(center)
    scene.layout(road_pane, 'Road right spacer', fill_w=True, fill_h=True,
                 flexBasis=0, flexBasisUnitsValue='points')

    metrics = scene.layout(driving, 'Metrics pane', width=33.3333333,
                           fill_h=True, widthUnitsValue='percent',
                           flexDirectionValue='column')
    metrics.append(right)
    metrics.append(left)


def center_park_artwork(scene, driving, road_artwork):
    """Center the Park sprite and its shadow across the entire dashboard."""
    if driving.find("LayoutComponent[@name='Park full-width pane']") is not None:
        return
    park = road_artwork.find("Image[@name='Park front three-quarter vehicle']")
    if park is None:
        park = road_artwork.find("Image[@id='0:145']")
    ground = road_artwork.find("Node[@name='Park ground']")
    if ground is None:
        ground = road_artwork.find("Node[@id='0:889']")
    if park is None or ground is None:
        raise ValueError('Missing Park sprite or ground')
    overlay = scene.layout(driving, 'Park full-width pane', width=100, fill_h=True,
                           widthUnitsValue='percent', positionTypeValue='absolute',
                           positionLeft=0, positionLeftUnitsValue='percent',
                           flexDirectionValue='row')
    scene.layout(overlay, 'Park left spacer', fill_w=True, fill_h=True,
                 flexBasis=0, flexBasisUnitsValue='points')
    center = scene.layout(overlay, 'Park center', width=0, fill_h=True)
    scene.layout(overlay, 'Park right spacer', fill_w=True, fill_h=True,
                 flexBasis=0, flexBasisUnitsValue='points')
    artwork = scene.node(center, 'Park centered artwork', -960, -105,
                         scaleX=2.4, scaleY=2.4)
    for element in (park, ground):
        road_artwork.remove(element)
        artwork.append(element)
    driving.remove(overlay)
    driving.insert(0, overlay)
