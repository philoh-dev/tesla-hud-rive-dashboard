"""Exclusive view-specific MYJ SG sprites, without crossfade ghosting or roll."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parent
ASSET_DIR='assets/vehicle/model-y-juniper-stealth-grey/view-angles'
POSE_ASSETS={
    'ego': ASSET_DIR+'/ego-back-left-reference.png',
}
POSE_THRESHOLD=50
# Opaque body height of drive-chase.png (alpha >=224): y129..1004.
EGO_BODY_HEIGHT=875

def select_pose(current,angle):
    """Reference model: angled views only outside +/-50 steering-wheel degrees."""
    if angle>POSE_THRESHOLD:
        return 1
    if angle<-POSE_THRESHOLD:
        return -1
    return 0

def pose_machine(scene,doc,solo,poses,label):
    main=doc.find("Artboard[@name='Newhaven']")
    machine=main.find('StateMachine')
    layer=scene.el(machine,'StateMachineLayer',name=label+' exclusive pose',id=scene.ident())
    entry=scene.el(layer,'EntryState')
    scene.el(layer,'AnyState')
    scene.el(layer,'ExitState')
    states={pose:scene.ident() for pose in (0,1,-1)}
    scene.el(entry,'StateTransition',stateToId=states[0],duration=0)
    nodes={}
    for pose in states:
        animation_id=scene.ident()
        nodes[pose]=scene.el(layer,'AnimationState',id=states[pose],animationId=animation_id,reset=True)
        animation=scene.el(main,'LinearAnimation',name=label+f' exclusive pose {pose}',
                           id=animation_id,duration=1,fps=60,loopValue='oneShot')
        prop=scene.el(scene.el(animation,'KeyedObject',objectId=solo.get('id')),
                      'KeyedProperty',propertyKey=296)
        scene.el(prop,'KeyFrameId',frame=0,value=poses[pose],interpolationType='hold')
    rules={0:((1,(('greaterThan',POSE_THRESHOLD),)),
              (-1,(('lessThan',-POSE_THRESHOLD),))),
           1:((-1,(('lessThan',-POSE_THRESHOLD),)),
              (0,(('lessThanOrEqual',POSE_THRESHOLD),('greaterThanOrEqual',-POSE_THRESHOLD)))),
          -1:((1,(('greaterThan',POSE_THRESHOLD),)),
              (0,(('greaterThanOrEqual',-POSE_THRESHOLD),('lessThanOrEqual',POSE_THRESHOLD))))}
    for source,transitions in rules.items():
        for target,conditions in transitions:
            transition=scene.el(nodes[source],'StateTransition',stateToId=states[target],duration=0)
            for operator,value in conditions:
                condition=scene.el(transition,'TransitionViewModelCondition',opValue=operator)
                comparator=scene.el(condition,'TransitionPropertyViewModelComparator')
                scene.bind(scene.el(comparator,'BindablePropertyNumber'),'egoSteeringAngle',636)
                scene.el(condition,'TransitionValueNumberComparator',value=value)

def apply_angle_sprites(scene,doc):
    """Only the ego car changes pose; adjacent cars use fixed inner flanks."""
    vehicle=scene.assets['ego'].split('/')[-2]
    reference=vehicle=='model-y-juniper-stealth-grey'
    path=(POSE_ASSETS['ego'] if reference else
          f'assets/vehicle/{vehicle}/view-angles/ego-back-left-middle.png')
    asset_id='5:700'
    scene.el(doc,'ImageAsset',id=asset_id,name='Angle ego',file=path)
    geometry=json.loads((ROOT/ASSET_DIR/'geometry.json').read_text(encoding='utf-8'))
    (_,h),box,center=geometry['ego_reference' if reference else 'ego']
    native=doc.find(".//Node[@name='Native 800 pixel scene']")
    name='Driving ego vehicle'
    original=native.find(f"Image[@name='{name}']")
    index=list(native).index(original)
    group=scene.node(native,name+' view selector',float(original.get('x')),float(original.get('y')),
                     scaleX=float(original.get('scaleX')),scaleY=float(original.get('scaleY')))
    native.remove(group)
    native.remove(original)
    native.insert(index,group)
    for binding in list(original.findall("DataBindContext[@propertyKey='18']")):
        original.remove(binding)
        group.append(binding)
    for key,value in dict(x=0,y=0,scaleX=1,scaleY=1,rotation=0).items():
        original.set(key,str(value))
    solo=scene.el(group,'Solo',name=name+' exclusive poses',id=scene.ident(),
                  activeComponentId=original.get('id'))
    pose_ids={0:original.get('id')}
    scale=EGO_BODY_HEIGHT/(box[3]-box[1])
    for direction in (1,-1):
        mirror=-direction
        image=scene.el(solo,'Image',name=name+f' actual angle {direction}',id=scene.ident(),assetId=asset_id,
                       x=-mirror*center*scale,y=403.5-(box[3]-1-h/2)*scale,
                       scaleX=mirror*scale,scaleY=scale,rotation=0,samplerFilter='bilinear')
        pose_ids[direction]=image.get('id')
    solo.append(original)
    pose_machine(scene,doc,solo,pose_ids,name)
