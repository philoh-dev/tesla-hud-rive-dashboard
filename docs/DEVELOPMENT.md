# Development

Run commands from this standalone repository's root. No parent firmware
repository is needed; all active images and fonts are bundled.

The approved Stealth Grey Juniper design is authored in
`designs/model-y-juniper-stealth-grey/scene.rml`, with its compact images in
`assets/vehicle/model-y-juniper-stealth-grey/approved/`. Run
`python build.py --vehicle model-y-juniper-stealth-grey` to verify and export it
to `dashboard/model-y-juniper-stealth-grey.riv`. This source includes the 15%
footer, reference vehicle placement, curved roads and independent lane warning
colors. Other designs continue to use the Python scene generator. Root
`scene.rml` remains the reproducible generator source for those designs.

The approved blind-spot textures use a gamma 0.82 lift on body and glass RGB
pixels, preserving alpha and the lower rubber edge. Their contact shadows use
the current rear tire positions and narrower ground patches with the existing
gradient colors and opacities.

## Build

Requires Python 3 and official Rive CLI **1.6.0**. Set `RIVE_CLI` to a custom
executable, or place it at `.tooling/rive` (`.exe` on Windows), or on PATH.

```sh
python3 build.py
python3 -m unittest discover -s . -p 'test_*.py'
```

The build generates and verifies each vehicle scene, compiles all supported
dashboards and checks the 5,000,000-byte limit per export. Distributables are
`dashboard/<vehicle-design>.riv`; intermediate files stay under
ignored `build/`. The export embeds fonts and images and contains no runtime
scripts. No Rive login is required for these unsigned local builds.

Use `--vehicle model-3-highland-stealth-grey` with `build.py` or
`render_previews.py` to select one design. Use
`--vehicle model-y-juniper-white-multi-coat` for the white Juniper or
`--vehicle model-y-juniper-diamond-black` for Diamond Black, or
`--vehicle model-y-juniper-marine-blue` for Marine Blue. Quicksilver and Ultra Red
use `--vehicle model-y-juniper-quicksilver` and
`--vehicle model-y-juniper-ultra-red`. Without a flag, both scripts
process every entry in `generate.VEHICLES`. All Model Y Juniper paints use the Stealth Grey template layout, road
geometry, road playback bindings and mirrored blind-spot sprites, retaining
their own Park/Drive artwork. Other vehicle families retain their existing
layout and shared blind-spot assets. Both scripts restore canonical Model Y `scene.rml` in a `finally`
block, so build order does not change the committed default source.

The pre-Juniper Model Y in Deep Blue Metallic uses
`--vehicle model-y-legacy-deep-blue-metallic`. Its Park and Drive artwork is
separate from Juniper artwork; layout, telemetry and blind-spot vehicles remain
shared.

Highland paint variants use the same flags with IDs
`model-3-highland-pearl-white-multi-coat`, `model-3-highland-marine-blue`,
`model-3-highland-diamond-black`, `model-3-highland-ultra-red` and
`model-3-highland-quicksilver`.

The internal artboard is currently named `Newhaven` (see `rive.yaml`). Its
1800 Ãƒâ€” 1080 dimensions are authoring coordinates, not a fixed output resolution.
DashPilot's normalized 1080-unit height preserves artwork size while Layout fit
reflows the width. Main/status regions use a 4:1 height split. Within the
driving region, a two-thirds-width left pane centers the road scene and a
one-third-width right pane keeps the allowed-speed sign and cruise setting at
the top right, with current speed centered below. The scene artwork is sized for the Galaxy S26 Ultra's
3120 x 1440 landscape canvas. The road pane clips artwork at its boundaries,
and the footer spans the full width. Smaller viewport heights need a separate
artwork scale. Contain/Cover scale or crop the canvas instead of reflowing it.

Current speed and its muted unit are styled runs in the same text line, with
one thin space between them. This replaces the old digit-count positioning
formula and keeps km/h or mph directly beside the rendered digits. The numeric
font remains Inter Regular 110; the inline unit compensates for line fitting
to preserve the approved visible size.
The set-speed value and MAX caption are treated as one block, with that whole
block centered vertically on the speed-limit sign.
Their different font sizes require different text-box offsets; aligning the
boxes alone does not align the visible content.

## Actual renderer checks

Requires Pillow and a working graphics context:

```sh
python3 validate_states.py
python3 validate_assist.py
python3 validate_batteries.py
python3 validate_layout.py
python3 validate_theme.py
python3 validate_departure.py
python3 validate_steering.py
python3 validate_road.py
```

Fixtures and diagnostic controls live only under ignored `build/`; they are not
shipped in the dashboard. See [VALIDATION.md](../VALIDATION.md) for the unresolved
km/h-versus-mph road-playback comparison and limits of current testing.

## README images

Regenerate the committed screenshots from the current Rive source:

```sh
python3 render_previews.py --vehicle model-y-juniper-stealth-grey
```

This requires the Rive CLI and a graphics context. Outputs under
`docs/images/<vehicle-design>/` are actual 2340 × 1080 Rive renders with fixed
demo telemetry and cyan ambient lighting, not in-car captures or conceptual
mockups. The approved Stealth
Grey Juniper renders directly from `designs/model-y-juniper-stealth-grey`.
Each of six states is captured in both light and dark themes: Park, Drive with
Autopilot off, Autopilot on, blind spots occupied, blind spots with left turn
intent, and left turn intent alone. Driving previews use 130 km/h; turn signals
use their visible phase. The gallery is linked from the README. Omit `--vehicle`
to regenerate previews for all designs using their respective source paths.

## Data bindings

The host binds `DashViewModel`; the dashboard itself does not connect to BLE or
decode CAN frames. Speed and speed limit arrive in the selected display units.
Road animation converts mph to physical km/h internally.

- `egoSteeringAngle` (Number): steering-wheel degrees, negative left and
  positive right. It selects the existing vehicle poses beyond +/-50 degrees.
  Road boundaries and vehicle lane anchors stay straight and fixed at every
  steering angle. A speed-driven phase clock still scrolls the dashes, and
  occupied outer boundaries keep their independent reveal animation.
  `validate_steering.py` checks that road frames are identical at zero and full
  steering while car poses still switch.
- `gear`: 0 unknown, 1 P, 2 R, 3 N, 4 D.
- `fusedSpeedLimit` value 155 is DashPilot's unrestricted-road sentinel. The
  numeric speed-limit sign hides and the unrestricted sign from
  `assets/unrestricted-speed.svg` appears in its place. The supplied SVG is
  rasterized at 432 px from its exact circle and path coordinates by
  `prepare_unrestricted_sign.py`, then displayed at 216 px to keep the ring
  round and the stripes straight. Other positive values retain the numeric sign.
- Ambient lighting follows DashPilot's `codex/tesla-ambient-lighting` branch
  at `89b588d`. `ambientLightingColor` is an opaque Rive Color, sent after a
  valid lighting frame. `ambientLightingBrightness` remains a host Number but
  does not affect the dashboard. `ambientLightingAvailable` is a Boolean.
  A thin LED accent sits above the square-ended power rail at the footer's
  lower edge, with a soft 32 px rise. The rest of the 104 px footer stays on
  the theme background. Labels retain fixed theme contrast (white in dark mode,
  black in light mode), independent of the ambient hue. Missing availability
  restores the theme background. Private `_footer*` values are internal relays,
  not extra host inputs. Battery charge/warning colors stay unchanged. No
  bitmap, blur pass or additional animation loop is used. Run
  `python validate_ambient_footer.py` for renderer checks and live updates.
- `leftBlinker` / `rightBlinker`: 0 off, 1 dark phase, 2 bright phase.
- Blind-spot vehicles are grey for occupancy and red for matching turn intent,
  including the blink's dark phase.
  Occupied outer lane boundaries reveal from the bottom toward the horizon
  over 0.45 seconds, independently on each side. `_leftBoundaryReveal` and
  `_rightBoundaryReveal` are private animation fields. Occupancy still hides
  each outer boundary immediately when that side clears.
- Car and phone battery fills are orange at displayed percentages <=20 and
  green above 20, in both themes. `validate_scene_refinements.py` renders the
  battery threshold and cue placement.
- `accelPedalPos` is a clamped 0–100 percent Number and
  `accelPedalAvailable` is a Boolean. A phone-height footer pedal glyph appears
  only for valid readings, with the live percentage on its right. The icon is native Rive
  geometry, with no added image asset.
- `kickdownEnabled` (Boolean, default false) and `kickdownThreshold` (Number,
  default 80, clamped to 10–95) show an orange `KICKDOWN` label at the top center
  while a valid pedal reading meets or exceeds the threshold. DashPilot writes
  these four properties by name; the setting alone does not mean kickdown is active.
  The label is anchored to the responsive road center so it stays centered on
  wide phone displays.
- Juniper lane markings span 18% to 83% of canvas height behind the vehicles.
  Three equal lanes fill 32.4% of the canvas width at the horizon and 62.1%
  at the foreground. The outer lines are solid tapered strips. The inner
  lines use eight dashes with a 44% dash ratio and a 1.45 perspective exponent.
  Dashes scroll from the horizon through the foreground baseline.
  At 1080p the inner strokes taper from 4 to 16 px and the outer strokes from
  4 to 12 px. Paint fades in over the top 25% and out over the bottom 12%.
  Adjacent cars sit at 75% canvas height and use the projected lane width at
  their silhouette midpoint.
- `adasOn` (Boolean): blue road lines and Autopilot badge. Both use the flat
  Boolean Ã¢â€ â€™ string Ã¢â€ â€™ number converter from DashPilot's reference dashboard,
  without wrapping it in another group or an identity formula. Runtime checks
  cover initial off/on, engagement, disengagement and re-engagement in both themes.
  This verifies rendering when the host supplies the flag, not live CAN delivery.
- `accSetSpeed` (Number): cruise set speed in the host's selected display units,
  shown immediately left of the speed-limit sign whenever positive, independently
  of `adasOn` and `selfdriveActive`. Unknown,
  zero and negative values are hidden; the speed-limit sign remains independent.
  Its value uses Inter Regular, matching current speed. Labels use Inter Medium;
  speed-limit digits and the MAX caption use Inter SemiBold.
  Like DashPilot's `dash_demo.riv`, a direct native range mapper clamps the value
  to 0Ã¢â‚¬â€œ1 for opacity, without a formula or visibility state-machine transitions.
  `adasOn` changes only the MAX caption color: blue when true, muted when false.
  Checks include rendering with both assist flags off and with an idle-only state
  machine, without any assist visibility transitions.
- `powerLevel`: signed normalized power/recuperation percentage supplied by
  the host. Battery percentage uses floor rounding of usable energy.
- `darkMode`: live theme selection, default dark. `darkModeBackgroundGray` is
  exposed for compatibility but deliberately ignored to keep OLED black.
- `dataSourceType`: source identity, not a BLE connection-health indicator.
- `phoneBattery` (Number): phone charge percentage, clamped to 0Ã¢â‚¬â€œ100 and
  floored for display. Zero is valid; negative/unavailable values hide the
  entire phone widget. `showPhoneBattery` (Boolean) independently controls
  its visibility using a flat Boolean binding. The car widget retains
  `showCarBattery` and usable-energy calculation. Car battery has no separate
  car icon; the phone widget uses an original vector phone outline with a vertical
  charge fill. The separate phone battery glyph is gone. The fill turns orange
  at 20% or below, matching the car battery warning threshold. Car battery stays
  left; phone battery is right-anchored immediately left of the gear.
  Both battery percentages and percent signs use Inter Medium at 18 native pixels.
  The full-width power/recuperation rail sits at the bottom of the footer.
- `odometer` (Number) and `showOdometer` (Boolean): a whole-kilometre reading
  immediately after the car battery percentage, e.g. `123.456km`. Dot separators
  group every three digits; subsequent groups are zero-padded (`1.000.005km`).
  The inline km suffix has lower contrast in both themes. Negative/unavailable
  values hide the reading. The host's imperial odometer is converted back using
  its `0.621371` factor before flooring; this readout deliberately remains km.
  Separate metric/imperial branches and 1Ã¢â‚¬â€œ4-group text runs avoid scripts and
  provide live visibility/format changes without a host-side formatted string.

### Android system-theme limitation

The Rive file can only follow the host's `darkMode` Boolean; it cannot read
Android's system setting. In the inspected DashPilot Android main source,
`ConnectionViewModel` loads `darkMode` from `PREF_DARK_MODE`, not Android's
`uiMode`. `SettingsScreen` only displays its Dark mode control when the selected
dashboard manifest declares that setting, which can leave imported dashboards
without a visible control. Fixing automatic phone-theme following requires a
DashPilot host change (observe system night-mode changes and publish the resolved
Boolean through DisplaySettings/DashViewModel), not another `.riv` property.
See the upstream [settings implementation](https://github.com/softwiredtech/dashpilot/blob/main/dashpilot-android/app/src/main/java/com/softwiredtech/dashpilot/ui/SettingsScreen.kt)
and [display-settings loading](https://github.com/softwiredtech/dashpilot/blob/main/dashpilot-android/app/src/main/java/com/softwiredtech/dashpilot/viewmodel/ConnectionViewModel.kt).

Dark mode uses `#000000`; light mode uses `#ffffff`. Light-mode neutral lanes,
the sign face, power track and empty battery interior use `#ecf0f1`. Current
speed, power fill, gear and battery percentage use `#2d3436`. Recuperation and
battery charge stay green. Autopilot lanes stay blue in both themes.

Park/Drive car views switch instantly. Park hides road and speed/power
instruments. Stopped D/R show perspective direction cues, with the closer
Reverse cue larger. On departure, the cue travels 40 native pixels and fades
from 30% opacity over 0.4 seconds, resetting when stopped. The static Park car
does not rotate or animate.

Turn signals are original vector paths generated by `turn_signal_points` in
`generate.py`, not PNG assets. Their 32 Ãƒâ€” 36 native-pixel outline has a
9-pixel-long, 14-pixel-thick shaft and a larger 23 Ãƒâ€” 36 arrowhead (previously 17 Ãƒâ€” 30).
They retain mirrored geometry and existing off/50%-opacity/100%-opacity bindings.

## GitHub Actions

[Dashboard CI](../.github/workflows/dashboard.yml) runs on pushes, pull requests
and manual dispatch with an `ubuntu-24.04` x86_64 runner and read-only token.
It runs regression tests before regeneration, installs the pinned CLI and its
EGL/GLES, X11/Wayland, C++ and zlib runtime libraries, verifies/builds the RML,
checks export size and uploads the dashboard, source and checksum for 30 days.

CLI archive SHA-256 verification is implemented in
[ci/install_rive_cli.py](../ci/install_rive_cli.py). There is no publishing,
login, remote creation or automatic commit. Portable CI does not run the GPU
checks and does not clear known runtime failures or certify phone performance.

### MYJ SG reviewed road projection

`python build.py --vehicle model-y-juniper-stealth-grey` builds the road and adjacent vehicle layout from `myj_projection.py`. Adjacent vehicles stay at a fixed depth and fade in over eight frames. Sprite contact metrics come from the opaque silhouette, keeping builds stdlib-only.

### Vehicle poses

The straight road's lane markings scroll with speed. Blind-spot cars stay at
fixed lane depth and fade in on detection. Both warning and normal states use
the same inward-facing view, mirrored on the right.

`vehicle_angles.py` uses a Rive Solo to show one ego pose at a time. Raw
`egoSteeringAngle` selects an angled view above +50° or below −50° and the
straight rear view within that range. All ego poses share the rear tire baseline.

### Compact export packaging

The approved Model Y Juniper Stealth Grey design is compiled through
`prepare_approved_export()`. It shares duplicate stateless formulas and removes
internal authoring names from a temporary export scene, preserving the editable
approved scene and its embedded assets. The output is 717,340 bytes, down from
756,783 bytes (5.2%). A dark driving render with kickdown active matched the
uncompacted source pixel for pixel.

`build.py` compiles an isolated `build/compact-export` project prepared by
`optimize_export.py`. It embeds committed Inter font subsets and a 640x585 ego
image from `assets/optimized`, while leaving editable source assets and canonical
`scene.rml` intact. Image scale compensation preserves the original displayed
dimensions, position and contact baseline, including the universal dashboard.
The MYJ SG output is 2,697,844 bytes, down 38.7% from 4,404,728 bytes. See
`assets/optimized/README.md` for coverage, licenses and derivative regeneration.

### Juniper paint variants

`juniper_variants.py` lists colors promoted to the approved Stealth Grey
projection/animation template. `python recolor_juniper.py PAINT` creates Park,
rear chase and intermediate steering views directly from the immutable Stealth
Grey PNG pixels. Only masked paint color changes; source alpha, image dimensions,
protected glass/trim, tire baselines and all scene geometry remain unchanged.
The shared masks are in the Stealth Grey `paint-masks/` folder. The script checks
alpha equality and unchanged unmasked pixels before saving, creates a compact
640x585 chase derivative, and refreshes checksum manifests. Regeneration needs
Pillow; normal builds and regression tests remain stdlib-only. Other vehicle
families and their compiled exports are not part of this rollout.

All six Model Y Juniper colors now use the approved scene template. Each of the five additional paint exports was built, verified, regression-tested and pushed separately. The Stealth Grey export and non-Juniper compiled dashboards remain unchanged by this paint rollout.

### Shared road projection samples

`road_projection_cache.py` publishes shared Y samples for the scrolling inner
dashes, including a horizon entry slot. Both ends of each dash follow the phase.
Neutral, warning and assist styles reuse them. Solid outer lines use only their
occupancy reveal.
`_laneSample*` fields are
private and use the separate `9:*` ID namespace. Host IDs and universal
`vehicleDesign` remain stable. Tests cover continuous wrapping, perspective
spacing, straight boundaries and steering-independent playback. Rebuild the
Juniper exports with `build.py` as usual.

### Texture memory (separate from .riv download size)

Export packaging also shares byte-identical stateless formula converters and
removes internal draw/transform/converter authoring names. Editable `scene.rml`
retains those names. Host VM/property, artboard, state-machine and animation names,
stateful interpolators, artwork and fonts are preserved. For the current MYJ SG
build this reduces 1,761,464 bytes to 1,646,516 bytes (6.53%). This is a file-size
reduction, not a measured phone RAM or frame-rate improvement.

After downsampling compensation, `optimize_export.py` uses committed
`assets/optimized/textures.json` to trim fully transparent PNG borders with one
transparent texel retained for filtering. Pixel coordinates and image origins
are compensated, including mirrored poses and bottom-aligned Park images.
Duplicate left/right ImageAssets reference one shared texture. No resolution,
opaque artwork or animation is removed. `prepare_texture_assets.py` regenerates
these derivatives with Pillow after compact assets or paint recolors change.
Normal builds remain stdlib-only; tests verify source/output hashes and retained
texel registration.

For a Juniper, embedded textures fall from 12 to 10 and the uncompressed RGBA
payload estimate falls from 5.596 to 4.278 MiB (23.6%). This is **not total viewer
RAM or GPU memory**: RiveViewer also has runtime allocations and rendering
resources. Drive, steering and Park renderer comparisons had mean RGB error
below 0.002 on a 0-255 scale, attributable to subpixel rasterization after origin
compensation. Actual viewer memory must be measured on the target device; the
reported 29 MB cannot be inferred from the .riv size or PNG sizes alone.
