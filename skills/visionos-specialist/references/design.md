# Designing for visionOS

Use Apple’s Human Interface Guidelines for [spatial layout](https://developer.apple.com/design/human-interface-guidelines/spatial-layout/), [eyes](https://developer.apple.com/design/human-interface-guidelines/eyes), [immersion](https://developer.apple.com/design/human-interface-guidelines/immersive-experiences), [typography](https://developer.apple.com/design/human-interface-guidelines/typography), motion, ornaments, windows and materials, alongside [WWDC25 session 303](https://developer.apple.com/videos/play/wwdc2025/303/). Apple words most of these as guidance ("aim to", "prefer", "in general"), so treat them as strong defaults and say so when you depart from one.

## Contents

1. How people point: eyes and hands
2. Sizes and spacing
3. Where to put things
4. Windows, glass and ornaments
5. Type
6. Depth
7. Motion and comfort
8. Immersion
9. Quick numbers

## 1. How people point: eyes and hands

People look at a target and pinch. Eyes make small involuntary movements, so targets need room, and the app receives the selected target without a raw gaze stream.

- Give every interactive element a hover effect, including custom controls and selectable 3D objects. Without one, people cannot tell what will respond.
- Hover can change appearance only. A design that needs gaze to trigger something cannot be built; ask for a tap.
- Prefer rounded shapes: circles, pills, rounded rectangles. Eyes are drawn to corners, which pulls focus off the centre.
- A control made of several parts (an icon with a label) needs one hover region covering all of it.
- Prefer indirect look-and-pinch for most things. Keep direct touch for nearby objects and short interactions, because holding an arm up tires people quickly.
- Do not reveal a new tappable control the moment someone looks at something. Their eyes jump to it and the pinch lands on the wrong target.

## 2. Sizes and spacing

- Give each interactive element at least **60 points** of space. The visible control can be smaller, as long as the space allotted to it is 60 points.
- Put the centres of regular buttons at least **60 points** apart, with **16 points** or more of space between them. For 44-point buttons a 16-point gap gives 60-point centre spacing.
- Do not let controls overlap other interactive elements.
- For 3D objects at fixed scale, 60 points is about 2.5 degrees of view, roughly 4.4 cm at one metre.

A point on visionOS is an angle. Windows use dynamic scale: they grow as they move away and shrink as they come near, so they look the same size and stay usable at any distance. Use fixed scale sparingly, for non-interactive objects that should look like real things.

## 3. Where to put things

- Centre the important content in the field of view. Avoid assuming an exact viewing angle. ARKit’s configured field-of-view checks describe fit for a specified boundary.
- Place content people read or use for a while **at least about one metre** away. Closer placement suits brief interactions only.
- Do not anchor content to the head. Content that stays fixed in front of the eyes makes people feel stuck, more so when it covers passthrough. Anchor to the room or to a window.
- Avoid layouts that make the eyes jump repeatedly across a wide area or between depths.
- The default window is 1280 by 720 points, placed about two metres in front of the person.

## 4. Windows, glass and ornaments

- Keep the window's glass background and prefer translucency to opaque colour. Glass lets people stay aware of their room and keeps content legible in any lighting.
- Put a window's controls in ornaments, toolbars and tab bars. These float just in front of the window edge and keep the content area clear.
- Use the system toolbar and tab bar where they fit; they become ornaments automatically.
- Keep an ornament no wider than its window. On a volume, avoid the edge that already holds a toolbar or tab bar and prefer one extra ornament.
- Keep windows fairly small. A large window that moves can make people feel that they are the ones moving.

## 5. Type

- Default text size is **17 pt**; the minimum is **12 pt**.
- The system font is SF Pro. Body and title styles render bolder on visionOS than elsewhere. Two extra styles exist for wide editorial layouts: Extra Large Title 1 and Extra Large Title 2.
- Use the semantic text styles and system vibrancy. Text is white by default against glass.
- Avoid Ultralight, Thin and Light weights.
- Text with no background: make it bold, and generally skip drop shadows, since there may be no surface for a shadow to fall on.
- Keep text flat. Extruded 3D text suits small decorative use only.
- A label attached to an object in space should turn to face the person as they move (billboarding), or it is read at an angle.

## 6. Depth

- Use depth to show hierarchy: the thing in use comes forward, the rest recedes. Small differences are enough.
- Too many depth changes, or frequent ones, tire the eyes.
- In general do not add depth to text.

## 7. Motion and comfort

Vision is how people sense their own movement, so motion on screen can feel like motion of the body.

- Avoid sustained oscillation, most of all near **0.2 Hz**. If something must oscillate, keep the amplitude low and consider making it translucent.
- Avoid motion at the edges of the field of view. If something must move there in an immersive scene, match its brightness to the rest of the content.
- In general do not rotate the virtual world, even under the person's control. Use a quick fade out, change direction, and fade back in.
- Do not move the whole surroundings past the person, as when carrying a player through a scene, without giving them a stationary frame of reference.
- For large moving objects that cover much of the view, raise translucency or lower contrast while they move.
- When an object's journey from one place to another conveys nothing, fade it out, move it, and fade it in.
- A portrait progressive space keeps stable surroundings at the sides, which helps in high-motion content.
- App Store Connect asks every visionOS app to declare its motion, such as quick turns and sudden camera changes. Answer accurately.

## 8. Immersion

- Launch in the Shared Space or in `.mixed`. Let people choose to go deeper.
- Provide a clear, visible control to enter and to leave immersion. Do not require the Digital Crown or system controls as the only way out.
- In `.progressive` and `.full`, the system sets a boundary about **1.5 metres** from where the person's head started. Near it the scene fades and passthrough comes back. If people need to move further, use `.mixed`.
- `.mixed` has no boundary. The system makes nearby content semi-transparent when the person gets close to a real object.
- Progressive immersion defaults to a range of **120 to 360 degrees**, adjusted with the Digital Crown.
- Tint passthrough subtly if at all. Bright or dramatic tints distract.
- If you draw virtual hands and hand tracking is interrupted, fade them out and show the real hands.
- Controls that auto-hide (playback controls, for example) should stay visible while the person is looking at them. Standard video players do this already.

## 9. Quick numbers

| Thing | Value |
|---|---|
| Space for each interactive element | 60 pt |
| Button centres apart | 60 pt or more |
| Space between buttons | 16 pt or more |
| Default and minimum text size | 17 pt, 12 pt |
| Comfortable distance for sustained content | about 1 m or more |
| Default window | 1280 by 720 pt, about 2 m away |
| Movement boundary, progressive and full | about 1.5 m |
| Progressive immersion range | 120 to 360 degrees |
| Oscillation to avoid | around 0.2 Hz |
