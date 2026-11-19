#!/usr/bin/env python3
"""Native checks for straight road playback and independent steering poses."""
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET

from PIL import Image,ImageChops
from generate import ROOT,Scene
from optimize_export import compact_document,compact_runtime_objects


def main():
    output=ROOT/'build'/'steering-validation'
    local=ROOT/'.tooling'/('rive.exe' if os.name=='nt' else 'rive')
    cli=os.environ.get('RIVE_CLI') or (str(local) if local.exists() else shutil.which('rive'))
    if not cli:
        raise SystemExit('Install Rive CLI 1.6.0 or set RIVE_CLI.')

    def fixture(name,hide_vehicles):
        folder=output/name
        folder.mkdir(parents=True,exist_ok=True)
        scene=Scene()
        document=scene.build()
        if hide_vehicles:
            native=document.find(".//Node[@name='Native 800 pixel scene']")
            hidden=scene.node(native,'Validation hidden cars',opacity=0)
            for label in ('left blind spot','right blind spot',
                          'Driving ego vehicle view selector','Driving tire and chassis contact'):
                node=native.find(f"Node[@name='{label}']")
                native.remove(node)
                hidden.append(node)
        compact_runtime_objects(compact_document(document))
        ET.ElementTree(document).write(folder/'scene.rml',encoding='unicode')
        (folder/'rive.yaml').write_text('name: steering_validation\nmain: Newhaven\n')
        return folder

    def capture(folder,name,angle,frames=35):
        png=output/(name+'.png')
        result=subprocess.run([cli,str(folder),f'--screenshot={png}',
            '--viewport=1800x1080','--fit=layout','--data=egoSpeed=103',
            f'--data=egoSteeringAngle={angle}',f'--advance={frames}'],
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if result.returncode:
            raise RuntimeError(result.stdout)
        return Image.open(png).convert('RGB')

    road=fixture('road-only',True)
    straight=capture(road,'road-straight',0)
    for angle in (-180,180):
        turned=capture(road,f'road-steering-{angle}',angle)
        assert ImageChops.difference(straight,turned).getbbox() is None,angle
    later=capture(road,'road-scrolling',0,frames=45)
    assert ImageChops.difference(straight.crop((0,340,1800,860)),
                                later.crop((0,340,1800,860))).getbbox() is not None
    cars=fixture('complete',False)
    before=capture(cars,'car-straight',0)
    for angle in (-180,180):
        after=capture(cars,f'car-steering-{angle}',angle)
        for box in ((180,540,640,870),(1160,540,1620,870)):
            assert ImageChops.difference(before.crop(box),after.crop(box)).getbbox() is None,angle
        box=(780,500,1020,740)
        assert ImageChops.difference(before.crop(box),after.crop(box)).getbbox() is not None,angle
    print('Native checks passed: road and blind-spot cars unchanged at +/-180 degrees; dashes scroll and the ego pose switches.')


if __name__=='__main__':
    main()
