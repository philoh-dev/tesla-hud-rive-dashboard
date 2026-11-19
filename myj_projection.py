"""Straight road and vehicle placement for the Juniper driving scene."""
from math import hypot
from pathlib import Path
import xml.etree.ElementTree as ET
from generate import PARK, FORMULAS, REFERENCE_EGO_FILE
from road_projection_cache import (INNER_STROKE,OUTER_STROKE,
                                   ROAD_CONTACT_Y,Y_TOP,Y_BOTTOM,lane_width,
                                   stroke_width,boundary_x,dash_y)
ROOT = Path(__file__).resolve().parent

EGO_CHASE_SCALE = 109/946
EGO_WIDTH_GAIN = 1.06
EGO_LOWERING = .20*875*EGO_CHASE_SCALE
CONTACT_Y = ROAD_CONTACT_Y + EGO_LOWERING
ADJACENT_CONTACT_Y = .75*480
ADJACENT_BODY_HEIGHT = 153
ADJACENT_SPRITE_FOOT = 67
ADJACENT_REAR_X = -9.0
# Midpoint of the opaque silhouette, averaged between the grey and red sprites.
ADJACENT_BODY_CENTER_X = -7.0
ADJACENT_SCALE = 89.5/ADJACENT_BODY_HEIGHT
ADJACENT_MID_Y = ADJACENT_CONTACT_Y-ADJACENT_BODY_HEIGHT*ADJACENT_SCALE/2
EGO_CHASE_Y = CONTACT_Y-(1003-599.5)*EGO_CHASE_SCALE


def adjacent_lane_x(side):
    return 400+side*1.05*lane_width(ADJACENT_MID_Y)


def fade_road_paint(scene,paint,color,light):
    """All paint shares a stationary, screen-space fade at both clip planes."""
    paint.remove(paint.find('SolidColor'))
    gradient=scene.el(paint,'LinearGradient',startX=0,startY=Y_TOP,endX=0,endY=Y_BOTTOM)
    # Sample smoothstep so the fades ease into and out of the solid middle.
    for start,span in ((0,.25),(1,-.12)):
        steps=range(5) if span>0 else range(4,-1,-1)
        for step in steps:
            t=step/4
            alpha=round(255*t*t*(3-2*t))
            stop=scene.el(gradient,'GradientStop',position=start+span*t,
                          colorValue=f'{alpha:02X}'+color[2:])
            if light:
                scene.theme_color(stop,color,light)


def solid_outer_boundary(scene,parent,side,lane,color):
    """A tapered strip with a top edge that reveals upward on occupancy."""
    span=Y_BOTTOM-Y_TOP
    slope=(boundary_x(lane,Y_BOTTOM)-boundary_x(lane,Y_TOP))/span
    # Convert perpendicular stroke width to horizontal strip width.
    edge_scale=hypot(1,slope)/2
    edges=[[(boundary_x(lane,y)+edge*stroke_width(y,OUTER_STROKE)*edge_scale,y)
            for y in (Y_TOP,Y_BOTTOM)] for edge in (-1,1)]
    vertices=scene.polygon(parent,f'Projected solid outer {side}',
                           edges[0]+edges[1][::-1],color)
    fade_road_paint(scene,parent[-1].find('Fill'),color,'FF89969F')
    for vertex in vertices:
        vertex.set('radius','0')
    reveal=f'_{side}BoundaryReveal'
    for index,edge in ((0,edges[0]),(3,edges[1])):
        vertex=vertices[index]
        top_x,bottom_x=edge[0][0],edge[1][0]
        scene.bind(vertex,reveal,24,scene.formula(
            f'{side} solid outer edge {index} reveal X',f'{bottom_x}+({top_x-bottom_x})*input'))
        scene.bind(vertex,reveal,25,scene.formula(
            'Solid outer boundary reveal Y',f'{Y_BOTTOM}-{span}*input'))

def radial_contact(scene,parent,x,y,w,h,color,light=None):
    shape=scene.el(parent,'Shape',name='Soft radial ground contact',x=x,y=y,
                   scaleY=h/w,id=scene.ident())
    scene.el(shape,'Ellipse',width=w,height=w)
    radial=scene.el(scene.el(shape,'Fill'),'RadialGradient',
                   startX=0,startY=0,endX=w/2,endY=0)
    for position,factor in ((0,1),(.45,.65),(1,0)):
        alpha=round(int(color[:2],16)*factor)
        stop=scene.el(radial,'GradientStop',position=position,
                      colorValue=f'{alpha:02X}'+color[2:])
        if light:
            scene.theme_color(stop,color,light)

def stabilize_blind_spots(document):
    """Occupancy is presence, not a measured relative position or velocity."""
    main=document.find("Artboard[@name='Newhaven']")
    machine=main.find('StateMachine')
    for side in ('left','right'):
        layer=machine.find(f"StateMachineLayer[@name='{side} independent car motion']")
        assert layer is not None
        machine.remove(layer)
        for state in ('still','moving'):
            animation=main.find(f"LinearAnimation[@name='{side} car motion {state}']")
            assert animation is not None
            main.remove(animation)
        arrival=main.find(f".//Node[@name='{side} blind spot arrival']")
        arrival.set('x','0')
        arrival.set('y','0')
        for state in ('hidden','visible','exiting'):
            animation=main.find(f"LinearAnimation[@name='{side} arrival {state}']")
            animation.set('duration','1' if state=='hidden' else '8')
            for child in list(animation):
                animation.remove(child)
            obj=ET.SubElement(animation,'KeyedObject',objectId=arrival.get('id'))
            prop=ET.SubElement(obj,'KeyedProperty',propertyKey='18')
            frames={'hidden':((0,0),),'visible':((0,0),(8,1)),
                    'exiting':((0,1),(8,0))}[state]
            for frame,value in frames:
                ET.SubElement(prop,'KeyFrameDouble',frame=str(frame),value=str(value),
                              interpolationType='linear')
        # Opacity already supplies the entire transition, without another blend.
        layer=machine.find(f"StateMachineLayer[@name='{side} blind spot arrival']")
        for transition in layer.iter('StateTransition'):
            transition.set('duration','0')

def apply_projection(scene, document):
    stabilize_blind_spots(document)
    # Let the road fade into the clear space above the footer without moving it.
    region=document.find(".//LayoutComponent[@name='Driving region 80 percent']")
    region.set('clip','false')
    native=document.find(".//Node[@name='Native 800 pixel scene']")
    # Place stop/departure cues outside the approved chase sprite's silhouette.
    # The old forward cue sat at the horizon; reverse was hidden under the car.
    for label,y in (('Forward',200.0),('Reverse',CONTACT_Y+22)):
        cue=native.find(f"Node[@name='{label} stopped direction']")
        cue.set('y',str(y))
        if label=='Reverse':
            arrow=cue.find('Node/Shape')
            arrow.set('scaleX','0.9')
            arrow.set('scaleY','0.9')
            # Keep the upper clearance and fit the tip inside the driving clip.
            top=min(float(v.get('y')) for v in arrow.findall('PointsPath/StraightVertex'))
            arrow.set('y',str(.1*top))
    road=document.find("Artboard[@name='Road motion']")
    road.set('height',str(Y_BOTTOM))
    for node in list(road.findall('Node')):
        if 'lanes' in node.get('name','').lower():
            road.remove(node)
    from road_projection_cache import (ROWS,add_projection_cache,
                                       projected_dash_x,dash_stroke_expression,dash_opacity_expression,sample_name)
    add_projection_cache(scene,road)

    for side in ('left','right'):
        reveal=scene.node(road,side+' outer boundary reveal clock')
        timing=scene.ident()
        scene.el(scene.document,'DataConverterInterpolator',id=timing,
                 name=side+' outer boundary reveal timing',duration=.45,
                 interpolationType='linear')
        scene.bind(reveal,side+'BlindSpot',13,scene.chain(side+' boundary reveal target',
                   scene.formula(side+' boundary reveal occupancy',FORMULAS[side+' Occupied']),timing))
        scene.bind(reveal,'_'+side+'BoundaryReveal',13).set('direction','true')

    # First siblings draw on top: warnings, assist blue, then neutral theme.
    styles=(('left warning','FFE02020',-1),('right warning','FFE02020',1),
            ('Assist','FF0071FF',0),('Neutral','FFD9E0E3',0),
            ('Outer corridor','FF566068',0))
    for label,color,warning_side in styles:
        group=scene.node(road,label+' lanes')
        if warning_side:
            side_name='left' if warning_side<0 else 'right'
            scene.opacity(group,side_name+'BlindSpot',
                          f'min(1,max(0,input))*min(1,max(0,{side_name}Blinker))',
                          'Projected '+side_name+' warning visibility')
        elif label=='Assist':
            scene.bind(group,'adasOn',18,'2:3')
        elif label=='Neutral':
            scene.opacity(group,'adasOn','1-input','Neutral road without assist')
        for side in ((warning_side,) if warning_side else (-1,1)):
            side_name='left' if side<0 else 'right'
            if label=='Outer corridor':
                lane_parent=scene.node(group,side_name+' occupied outer boundary')
                scene.opacity(lane_parent,side_name+'BlindSpot',
                              FORMULAS[side_name+' Occupied'],
                              side_name+' outer boundary occupancy')
                solid_outer_boundary(scene,lane_parent,side_name,side*1.5,color)
                continue
            lane=side*.5
            light='FF687780' if label=='Neutral' else None
            for row in range(ROWS):
                ys=[dash_y(row,end) for end in (0,1)]
                initial=[(boundary_x(lane,y),y) for y in ys]
                vertices=scene.polygon(group,f'Projected {label} {side} dash {row}',
                                       initial,color,stroke=stroke_width(sum(ys)/2,INNER_STROKE),closed=False)
                stroke=group[-1].find('Stroke')
                stroke.set('id',scene.ident())
                fade_road_paint(scene,stroke,color,light)
                near=sample_name(row,1)
                scene.bind(stroke,near,47,scene.formula(
                           f'Projected inner dash {row} stroke',dash_stroke_expression(row,INNER_STROKE)))
                opacity=dash_opacity_expression(row)
                if not warning_side:
                    # Only one paint style contributes to the fade. Otherwise
                    # the blue and grey strokes show through a red warning.
                    opacity=(f'({opacity})*(1-min(1,max(0,{side_name}BlindSpot))*'
                             f'min(1,max(0,{side_name}Blinker)))')
                scene.bind(group[-1],near,18,scene.formula(
                           f'{label} {side_name} dash {row} opacity',opacity))
                for endpoint,vertex in enumerate(vertices):
                    vertex.set('radius','0')
                    sample=sample_name(row,endpoint)
                    scene.bind(vertex,sample,24,scene.formula(
                        f'Projected inner boundary {side} X',projected_dash_x(lane)))
                    scene.bind(vertex,sample,25)

    native=document.find(".//Node[@name='Native 800 pixel scene']")
    # Register the silhouette at the shared tire depth and position it by its visual center.
    body_width = 150
    density = 2.0
    foot = ADJACENT_SPRITE_FOOT
    scale=ADJACENT_SCALE
    rear_x,rear_y=ADJACENT_REAR_X,foot
    wheel_contacts = [(rear_x-59.5,foot),(rear_x+59.5,foot)]
    for side,sign in (('left',-1),('right',1)):
        target,contact_y=adjacent_lane_x(sign),ADJACENT_CONTACT_Y
        mirror=-sign
        car=native.find(f"Node[@name='{side} blind spot']")
        local=car.find(f".//Node[@name='{side} independent car motion']")
        images=list(local.findall('Image'))
        placement=scene.node(local,side+' projected lane placement',
                             target-float(car.get('x'))-mirror*ADJACENT_BODY_CENTER_X*scale,
                             contact_y-foot*scale-float(car.get('y')),
                             scaleX=mirror*scale,scaleY=scale)
        for image in images:
            local.remove(image)
            # Left is viewed from rear-right; right shows its mirrored inner
            # left flank. No roll/flat-image rotation that implies lane crossing.
            image.set('scaleX','1')
            image.set('rotation','0')
            if image.get('name')==side+' grey vehicle':
                # A warning replaces the neutral artwork, so independent
                # raster silhouettes cannot show through each other's edges.
                scene.opacity(image,side+'Blinker',f"1-({FORMULAS[side+' Warning']})",
                              side+' neutral only outside warning')
            placement.append(image)
        shadow=scene.node(placement,side+' attached tire and chassis occlusion')
        patches=[(x,y+.2*density,9*density,3.5*density,'D0000000',None) for x,y in wheel_contacts]
        patches.extend(((rear_x,rear_y,body_width*.88,6*density,'90000000',None),
                        (rear_x,rear_y+.5*density,body_width*1.08,10*density,'90343A40','90000000')))
        for x,y,w,h,color,light in patches:
            radial_contact(scene,shadow,x,y,w,h,color,light)
        assert contact_y>CONTACT_Y
    ego=native.find("Image[@name='Driving ego vehicle']")
    ego.set('x','400')
    ego.set('y',str(EGO_CHASE_Y))
    ego.set('scaleX',str(EGO_CHASE_SCALE*EGO_WIDTH_GAIN))
    ego.set('scaleY',str(EGO_CHASE_SCALE))
    ground=scene.node(native,'Driving tire and chassis contact',400,EGO_CHASE_Y)
    scene.opacity(ground,'gear',f'1-({PARK})','Driving contact shadow visible')
    native.remove(ground)
    native.insert(list(native).index(ego)+1,ground)
    # Theme the ambient receiving patch; contact occlusion is black in both
    # themes. The parent follows the ego vehicle's Park/Drive visibility.
    tires=(356,444)
    shadow_scale=1
    if scene.assets['ego'].endswith('/'+REFERENCE_EGO_FILE):
        # Measured from the registered rear sprite: opaque width 745 px,
        # rear tire centers at x=360 and 952 on its 1312 px canvas.
        tires=tuple(400+(x-656)*EGO_CHASE_SCALE for x in (360,952))
        shadow_scale=745/946
    patches=[(x,CONTACT_Y-.5,12*shadow_scale,5,'D0000000',None) for x in tires]
    patches.extend(((400,CONTACT_Y,96*shadow_scale,10,'98000000',None),
                    (400,CONTACT_Y+2,118*shadow_scale,18,'90343A40','90000000')))
    for x,y,w,h,color,light in patches:
        radial_contact(scene,ground,(x-400)*EGO_WIDTH_GAIN,y-EGO_CHASE_Y,
                       w*EGO_WIDTH_GAIN,h,color,light)
    road_layer=native.find("NestedArtboard[@name='Speed driven road']")
    native.remove(road_layer)
    native.append(road_layer)
