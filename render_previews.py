#!/usr/bin/env python3
"""Capture current README images from the real Rive renderer, not mockups."""
import os
import argparse
import shutil
import subprocess

from generate import ROOT, generate, VEHICLES, DEFAULT_VEHICLE

# Explicit inputs prevent a design's demo defaults from leaking into a state.
BASE = dict(gear=4, egoSpeed=130, fusedSpeedLimit=130, powerLevel=35,
            adasOn=False, selfdriveActive=False, accSetSpeed=130,
            odometer=123456, showOdometer=True, phoneBattery=78,
            showPhoneBattery=True, showCarBattery=True, isImperial=False,
            alwaysOnBlindSpotMonitor=True, egoSteeringAngle=0,
            ambientLightingAvailable=True, ambientLightingColor='00FFFF',
            leftBlinker=0, rightBlinker=0,
            leftBlindSpot=0, rightBlindSpot=0)
STATES = (
    ('park', dict(gear=1, egoSpeed=0, fusedSpeedLimit=0, powerLevel=0, accSetSpeed=0)),
    ('drive', {}),
    ('drive-autopilot', dict(adasOn=True)),
    ('drive-blind-spot', dict(adasOn=True, leftBlindSpot=1, rightBlindSpot=1)),
    ('drive-blind-spot-turn-signal', dict(adasOn=True, leftBlindSpot=1,
                                         rightBlindSpot=1, leftBlinker=2)),
    ('drive-turn-signal', dict(adasOn=True, leftBlinker=2)),
)
PREVIEWS = tuple((f'{name}-{theme}', {**BASE, **state, 'darkMode': dark})
                 for name, state in STATES
                 for theme, dark in (('light', False), ('dark', True)))


def main():
    parser=argparse.ArgumentParser(description='Render all vehicle previews or one selected design.')
    parser.add_argument('--vehicle',choices=VEHICLES)
    args=parser.parse_args()
    local=ROOT/'.tooling'/('rive.exe' if os.name=='nt' else 'rive')
    cli=os.environ.get('RIVE_CLI') or (str(local) if local.exists() else shutil.which('rive'))
    if not cli:
        raise SystemExit('Install Rive CLI 1.6.0 or set RIVE_CLI.')
    generated = False
    try:
        for vehicle in (args.vehicle,) if args.vehicle else VEHICLES:
            if vehicle == DEFAULT_VEHICLE:
                project = ROOT / 'designs' / vehicle
            else:
                generated = True
                generate(vehicle)
                project = ROOT
            output=ROOT/'docs'/'images'/vehicle
            output.mkdir(parents=True,exist_ok=True)
            for name,values in PREVIEWS:
                arguments=[f'--data={key}={str(value).lower()}' for key,value in values.items()]
                subprocess.run([cli,str(project),f'--screenshot={output/(name+".png")}',
                                '--viewport=2340x1080','--fit=layout',*arguments,'--advance=35'],check=True)
    finally:
        if generated:
            generate(DEFAULT_VEHICLE)


if __name__=='__main__':
    main()
