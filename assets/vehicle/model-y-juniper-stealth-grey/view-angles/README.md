# Steering angle sprites

Built-in imagegen edits of the existing MYJ SG ego and adjacent car artwork.

Prompt set:
- Ego: preserve the Stealth Grey Juniper identity, 18-degree camera elevation and lighting; change azimuth to approximately 5 degrees from back-left, revealing the left flank; no image roll, flat-picture rotation, scenery or text; transparent background. Mirrored for the opposite turn.
- Adjacent: two equal-scale transparent atlas cells using the same minimalist grey car: rear-right azimuth approximately 19 degrees and 29 degrees at 20-degree elevation, narrower/wider inner flank; keep level wheel contact and zero camera roll.
- Warning: preserve the exact two-cell geometry; recolor all body, glass, wheels, tires, mirrors and underside red, using lighter/darker red for material contrast; preserve transparency.

Technical extraction crops the two atlas cells and downsamples to at most 440 pixels per side. Native Rive preserves road depth, lane offsets and visibility, while selecting one angle-specific image at a time. MYJ SG uses `vehicle_angles.py` to select these views exclusively without car image rotation. `geometry.json` stores the approved silhouette measurements so builds remain stdlib-only. Build the export with `python build.py --vehicle model-y-juniper-stealth-grey`.

Pose selection uses native Rive Solo components and zero-duration transitions. Angled views activate only when egoSteeringAngle > 50 or < -50 degrees; the inclusive [-50, 50] range uses the straight view. Differing silhouettes are never opacity-crossfaded.

The active ego steering sprite is ego-back-left-middle.png; the original ego-back-left.png is retained as a reference. Built-in image generation used both the original angle and drive-chase.png with the prompt: "Create a midpoint rear-left camera angle, with less flank than the existing angled sprite; preserve straight-view pitch, vehicle identity, paint, proportions and transparent background." Height and rear tire baseline normalization remain unchanged.

## Blind-spot sprites with a visible hood

The built-in image generator produced `grey-hood.png` and `red-hood.png`. Both sprites use a 234 × 280 canvas registered to the rear tires. Rive mirrors them for the right lane.

```text
Use case: stylized-concept
Asset type: a transparent blind-spot vehicle sprite for a Tesla-style driving visualization.
Input images: image 1 (photo of display) is the pose and silhouette reference; image 2 (transparent grey car) is the current sprite to improve and the style reference.
Render ONE neutral medium-grey compact electric crossover, viewed from above and behind on its right side, driving away toward the upper right. Keep the broad clean rear bumper in the lower foreground and a clearly readable right inner flank. The crucial change from the current sprite is to show a small but unmistakable piece of the FRONT: from this slightly higher chase camera, the near-side front fender and a little sliver of the hood's top surface must project beyond the far upper-right end of the greenhouse. A short hood crease and a subtly visible front wheel help read the front corner. Keep most of the grille and nose face occluded by the car, preserving the rear-chase view. Shape it like the stock UI icon in the photographed reference: rounded compact silhouette, short hood, clean solid surfaces, simple dark wheel profiles and a low wide rear fascia. Matte neutral grey with a restrained lighter shoulder edge and moderately darker, softly shaded grey glass. Use clean, minimal OEM 3D UI rendering that reads as a small symbol, with gentle ambient shading. Keep proportions upright and physically modeled. The full car including both visible wheels must be isolated on genuine transparent alpha, centered with generous padding. One grey car only. No road, lane markings, text, border, plate, UI, pink tint, separate ground shadow or decorative details.
```

```text
Use case: precise-object-edit
Asset type: the red blind-spot warning state of the existing grey Tesla-style driving UI sprite.
Input image: use the supplied transparent grey car as the exact edit target. Perform a color-only red palette conversion of the existing car. Keep the silhouette, camera, framing, pixel registration, hood sliver at the far upper right, rear bumper, every seam, visible wheel, transparency and all proportions identical. Recolor EVERY car surface, including the windows, wheels and shadows within the body. Use a vivid signal-red body with slightly darker red glass and deep crimson tires, and brighter red highlights. Keep the original shading and contrast structure. Keep the genuine transparent alpha, canvas size, position, and padding identical. Single isolated vehicle.
```

## Shallower blind-spot angle

The built-in image generator produced `grey-rear-hood.png` and `red-rear-hood.png`. They retain the earlier sprites’ visible height and tire baseline.

```text
Use case: precise-object-edit
Asset type: transparent grey adjacent-car sprite for a Tesla-style driving visualization.
Input image: the supplied grey car is the edit target and establishes its design and style.
Change only the camera azimuth. Move the camera toward the direct rear, about halfway between the current rear-right view and a perfectly straight rear view. Aim for approximately 12–15 degrees right of the rear centerline. The same car points slightly toward the upper right. The rear face should dominate, nearly symmetric across the width, with a slim but visible right flank. Keep the raised camera pitch and retain a small, clearly defined sliver of hood and the front-right fender at the far upper-right corner. Show less of the front wheel than the original. Keep the matte medium-grey finish, gently darker glass, rounded modern EV proportions, smooth bumper, and minimal OEM visualization style. Physically re-render the viewpoint. Preserve the full visible car and clean cutout on genuine transparent alpha. One grey car, no ground shadow, no text, no scene.
```

```text
Use case: precise-object-edit
Asset type: all-red warning state of the supplied grey blind-spot car sprite.
Recolor the supplied transparent car using only a red palette. Preserve its exact near-rear, slightly right-sided viewpoint, body silhouette, visible hood sliver and front corner, dimensions, position, transparency, wheel contact, and all existing shapes. Recolor every surface, including glass and wheels. Use vivid signal-red paint, darker muted crimson glass, deep red tires, and brighter red highlights following the existing shading. One isolated car on genuine transparent alpha.
```
