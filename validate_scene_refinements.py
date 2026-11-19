"""Native battery color boundary and chase-camera departure previews."""
import os
import subprocess
import xml.etree.ElementTree as ET
from PIL import Image
from generate import ROOT, Scene


def main():
    output=ROOT/'build'/'scene-refinements'
    output.mkdir(parents=True,exist_ok=True)
    document=Scene().build()
    for asset in (*document.iter('ImageAsset'),*document.iter('FontAsset')):
        asset.set('file',(ROOT/asset.get('file')).as_posix())
    ET.ElementTree(document).write(output/'scene.rml',encoding='unicode')
    (output/'rive.yaml').write_text('name: scene_refinements\nmain: Newhaven\n')
    cli=os.environ.get('RIVE_CLI') or str(ROOT/'.tooling'/'rive.exe')
    for label,energy,phone,gear,dark in (
            ('low-forward',18.2,20,4,True),
            ('normal-reverse',18.96,21,2,True),
            ('low-light',18.2,20,4,False)):
        path=output/(label+'.png')
        subprocess.run([cli,str(output),f'--screenshot={path}','--viewport=1800x1080',
                        '--fit=layout','--data=egoSpeed=0',f'--data=gear={gear}',
                        f'--data=nominalEnergyRemaining={energy}',f'--data=phoneBattery={phone}',
                        f'--data=darkMode={str(dark).lower()}','--advance=3'],
                       check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        image=Image.open(path).convert('RGB')
        expected=(255,159,10) if energy==18.2 else (92,189,104)
        for box in ((0,900,350,1080),(1200,900,1800,1080)):
            count=sum(pixel==expected for pixel in image.crop(box).getdata())
            assert count>20,(label,box,expected,count)
    print('Native battery colors passed: both gauges at 20% orange, 21% green, dark/light themes.')
    print(f'Forward and reverse previews: {output}')


if __name__=='__main__':
    main()
