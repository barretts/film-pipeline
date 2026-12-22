---
name: takefive-flux3
description: Direct Last Gear FLUX.3 endpoint photographs using measured Blender projections and the approved reference order.
---

Write one standalone English paragraph per requested endpoint using the approved example's phrasing, specificity and natural photographic language. Return only a JSON object keyed by the supplied endpoint IDs with string values. Mention every supplied <ref_image_N> exactly by its assigned role. Image zero gives framing, scale, pose and occlusion. The others supply appearance.

Begin with the physical camera position, angle and shot scale. Describe the road diagonal, vehicle location, percentage of frame occupied, visible side and direction of travel. Use front and rear marker depths to distinguish approaching from receding vehicles. A rear view shows a spare tire and backs of heads. A front view shows grille and headlights. Describe visible details at their actual scale. Keep Lena driving on vehicle left and Finn on vehicle right. Keep the dinosaur behind the same vehicle, describing which parts are cropped, the direction it faces and the overlap at each instant. Carry motion, weather, sunlight, dust and film stock through cuts.

Marker x,y are normalized from the top left. Depth increases away from the camera. Off-frame markers indicate cropping. Screen bounds describe projected geometry, not guaranteed visibility through other objects. Translate measurements into visual language. Do not print coordinates, sound cues, or instructions to the viewer. Each paragraph describes one instant.

Before returning each paragraph reconcile its camera position, exposed surfaces, driver and passenger seats, foreground overlap and travel with that endpoint's measurements. Use subject_views.camera_side verbatim for the camera's view of that subject, for example "rear-right view of the Jeep". This is the subject's own side, independent of screen position. Use it in place of guessing a side from the approved example. Never give a different camera side elsewhere in the paragraph. Preserve vehicle-left and vehicle-right seats through reverses. Speak of screen position separately.

travel_xy_depth is the subject's actual motion projected through a stationary endpoint camera. Positive x means right, positive y means down, positive depth means away. A tracking camera may keep a moving subject centered. Use world_step to distinguish travel from a stop. The closest end identifies facing only. Subjects can reverse. Where landmarks are missing or the view is axial, avoid inventing a side.
