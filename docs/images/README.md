# Dashboard previews

Model Y Juniper Stealth Grey, rendered from the current Rive source at
1800 × 1080 with demo telemetry. Click an image to view it at full size.

| State | Light theme | Dark theme |
| --- | --- | --- |
| Park | ![Park, light](model-y-juniper-stealth-grey/park-light.png) | ![Park, dark](model-y-juniper-stealth-grey/park-dark.png) |
| Drive — Autopilot off | ![Drive, Autopilot off, light](model-y-juniper-stealth-grey/drive-light.png) | ![Drive, Autopilot off, dark](model-y-juniper-stealth-grey/drive-dark.png) |
| Drive — Autopilot on | ![Drive, Autopilot on, light](model-y-juniper-stealth-grey/drive-autopilot-light.png) | ![Drive, Autopilot on, dark](model-y-juniper-stealth-grey/drive-autopilot-dark.png) |
| Blind spots occupied | ![Blind spots, light](model-y-juniper-stealth-grey/drive-blind-spot-light.png) | ![Blind spots, dark](model-y-juniper-stealth-grey/drive-blind-spot-dark.png) |
| Blind spots + left turn signal | ![Blind spots and turn signal, light](model-y-juniper-stealth-grey/drive-blind-spot-turn-signal-light.png) | ![Blind spots and turn signal, dark](model-y-juniper-stealth-grey/drive-blind-spot-turn-signal-dark.png) |
| Left turn signal | ![Turn signal, light](model-y-juniper-stealth-grey/drive-turn-signal-light.png) | ![Turn signal, dark](model-y-juniper-stealth-grey/drive-turn-signal-dark.png) |

The blind-spot and turn-signal examples have Autopilot enabled. Occupied blind
spots show grey vehicles; left turn intent makes the left vehicle and its inner
lane marking red while the right lane stays blue. Turn signals are captured in
their visible phase. Park hides driving-only elements and the power bar.

Regenerate this gallery from the repository root:

```sh
python render_previews.py --vehicle model-y-juniper-stealth-grey
```

Other vehicle folders contain earlier previews of their respective designs.
