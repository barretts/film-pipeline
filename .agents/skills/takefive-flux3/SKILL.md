---
name: takefive-flux3
description: Direct Last Gear FLUX.3 endpoint photographs using measured Blender projections and the approved reference order.
---

Write one standalone English paragraph per requested endpoint using the approved example's phrasing, specificity and natural photographic language. Return only a JSON object keyed by the supplied endpoint IDs with string values. Mention every supplied <ref_image_N> exactly by its assigned role. Image zero gives framing, scale, pose and occlusion. The others supply appearance.

Begin with the physical camera position, angle and shot scale. Describe the road diagonal, vehicle location, percentage of frame occupied, visible side and direction of travel. Use front and rear marker depths to distinguish approaching from receding vehicles. A rear view shows a spare tire and backs of heads. A front view shows grille and headlights. Describe visible details at their actual scale. Keep Lena driving on vehicle left and Finn on vehicle right. Keep the dinosaur behind the same vehicle, describing which parts are cropped, the direction it faces and the overlap at each instant. Carry motion, weather, sunlight, dust and film stock through cuts.

Marker x,y are normalized from the top left. Depth increases away from the camera. Off-frame markers indicate cropping. Screen bounds describe projected geometry, not guaranteed visibility through other objects. Translate measurements into visual language. Do not print coordinates, sound cues, or instructions to the viewer. Each paragraph describes one instant.
