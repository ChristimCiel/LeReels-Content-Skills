# Five complete effects

These are not templates to copy. They show how a sentence becomes a picture. You can paste each of them into `board.json` to try it, as long as the scene contains the words it uses.

## 1. A salary that gets eaten

- **They say**: "My salary comes in. First the rent, then the food, then the credit card, and this is what's left."
- **Thrown away**: a leaking money bag, a pie chart
- **Lens**: the word is the thing. "Salary" is a cookie, and every expense takes a bite.
- **How**: inside a `group`, `"blend": "erase"` cuts a hole into what was drawn before. The word wobbles at every bite, crumbs fall, and the last bite is the biggest, with a `shake`.
- **Shot**: `top`

```json
{"made": "Salary gets eaten", "why": "Every expense takes a bite out of the word salary, until only a little is left",
 "layers": [
   {"group": [
     {"text": "Salary", "size": 330, "fit": 940, "fill": "ink", "in": "none"},
     {"circle": 95, "blend": "erase", "x": 400, "y": -120, "at": "rent", "in": "pop"},
     {"circle": 70, "blend": "erase", "x": 300, "y": -165, "at": "rent+0.06", "in": "pop"},
     {"circle": 110, "blend": "erase", "x": 420, "y": 90, "at": "food", "in": "pop"},
     {"circle": 85, "blend": "erase", "x": 300, "y": 150, "at": "food+0.06", "in": "pop"},
     {"circle": 135, "blend": "erase", "x": 190, "y": -20, "at": "card", "in": "pop"},
     {"circle": 105, "blend": "erase", "x": 80, "y": 130, "at": "card+0.06", "in": "pop"},
     {"circle": 85, "blend": "erase", "x": 60, "y": -150, "at": "card+0.1", "in": "pop"}],
    "x": 540, "y": 1330, "rotate": [[0, 0], ["rent", 0], ["rent+0.08", 5, "out"], ["rent+0.5", 0, "spring"], ["food", 0], ["food+0.08", 6, "out"], ["food+0.5", 0, "spring"], ["card", 0], ["card+0.08", 9, "out"], ["card+0.6", 0, "spring"]]},
   {"star": 13, "points": 4, "inner": 7, "fill": "ink", "x": "840 + (rand(i)-0.5)*420*out(t/0.6)", "y": "1230 + (rand(i+9)-0.5)*260*out(t/0.6) + 700*t*t", "rotate": "t*500*(rand(i+3)-0.5)", "repeat": 14, "at": "rent", "for": 0.9},
   {"star": 13, "points": 4, "inner": 7, "fill": "ink", "x": "840 + (rand(i+20)-0.5)*420*out(t/0.6)", "y": "1430 + (rand(i+29)-0.5)*260*out(t/0.6) + 700*t*t", "repeat": 14, "at": "food", "for": 0.9},
   {"star": 13, "points": 4, "inner": 7, "fill": "ink", "x": "660 + (rand(i+40)-0.4)*600*out(t/0.6)", "y": "1330 + (rand(i+49)-0.5)*300*out(t/0.6) + 700*t*t", "repeat": 22, "at": "card", "for": 0.9}],
 "moves": [{"move": "shake", "at": "card", "for": 0.25, "much": 16}],
 "sounds": [["snap", "rent", 0.9], ["snap", "food", 0.9], ["snap", "card", 1.0], ["thump", "card", 0.8]]}
```

## 2. A barbell flattens the excuse

- **They say**: "You tell yourself tomorrow. Tomorrow never comes, so go now."
- **Thrown away**: a calendar with turning pages, somebody jogging
- **Lens**: force. At "never", a barbell falls from the sky and flattens "Tomorrow".
- **How**: the word has its `anchor` at the `bottom`, and only `sy` and `sx` move, so it looks pressed into the floor. The barbell waits outside the picture, falls faster and faster with `in`, and bounces once. Shake, `thud`, `boom` and a ring of lines all come at the moment it lands.
- **Shot**: `top`

```json
{"made": "Barbell flattens the excuse", "why": "Tomorrow never comes: a barbell drops and presses the word flat",
 "layers": [
   {"text": "Tomorrow", "size": 230, "fit": 760, "fill": "ink", "x": 540, "y": 1590, "anchor": "bottom", "in": "pop", "at": "yourself", "sy": [[0, 1], ["never", 1], ["never+0.07", 0.22, "in"], ["never+0.4", 0.34, "spring"]], "sx": [[0, 1], ["never", 1], ["never+0.07", 1.3, "in"], ["never+0.4", 1.2, "spring"]]},
   {"group": [
     {"rect": [900, 26], "radius": 13, "fill": "muted"},
     {"rect": [64, 330], "radius": 18, "fill": "accent", "x": -330},
     {"rect": [46, 240], "radius": 16, "fill": "accent2", "x": -396},
     {"rect": [64, 330], "radius": 18, "fill": "accent", "x": 330},
     {"rect": [46, 240], "radius": 16, "fill": "accent2", "x": 396}],
    "x": 540, "y": [[0, -500], ["never-0.35", -500], ["never+0.05", 1390, "in"], ["never+0.18", 1330, "out"], ["never+0.32", 1395, "in"]], "rotate": [[0, -7], ["never+0.05", -4], ["never+0.32", 2, "out"], ["never+0.6", 0, "spring"]]},
   {"line": [[0, 0], [0, -110]], "x": "540 + 420*cos(3.35 + i/n*2.9)", "y": "1560 + 120*sin(3.35 + i/n*2.9)", "rotate": "(3.35 + i/n*2.9)*57.3 + 90", "trim": [[[0, 0], [0.12, 0], [0.3, 1, "in"]], [[0, 0], [0.12, 1, "out"]]], "repeat": 9, "stroke": "ink", "width": 12, "at": "never+0.05", "for": 0.32}],
 "moves": [{"move": "shake", "at": "never+0.05", "for": 0.45, "much": 28}],
 "sounds": [["riser", "never-0.5", 0.6], ["thud", "never+0.05", 1.0], ["boom", "never+0.05", 0.9]],
 "dy": -70}
```

## 3. Messages circle their head

- **They say**: "You get interrupted all day and nothing gets done. Turn it off, and the world goes quiet."
- **Thrown away**: a shaking phone, a spinning clock
- **Lens**: they are in the room. The messages fly around the speaker's head. At "off", they all drop, and the sound stops.
- **How**: write the same card twice, once with `z: "back"` and once with `z: "front"`, and let `step()` hide it while it is on the other side. It really seems to go around the person. This example has one card. For five of them, replace `0*1.257` by `1*1.257` up to `4*1.257`, and change the symbols and words.
- **Shot**: `cutout`

```json
{"made": "Messages circle their head", "why": "Interrupted all day: messages fly around the head, and at off they all drop",
 "layers": [
   {"group": [
     {"panel": [440, 122], "in": "none"},
     {"icon": "chat-circle-dots", "size": 70, "x": -160, "fill": "mark", "in": "none"},
     {"text": "Got a sec?", "font": "note", "size": 48, "fit": 280, "x": -108, "anchor": "left", "fill": "type", "in": "none"}],
    "x": [[0, "face_x + 330*cos(T*1.6 + 0*1.257)"], ["off", "face_x + 330*cos(T*1.6 + 0*1.257)"]], "y": [[0, "face_y - 0.62*face_h + 120*sin(T*1.6 + 0*1.257)"], ["off", "face_y - 0.62*face_h + 120*sin(T*1.6 + 0*1.257)"], ["off+0.55", 2200, "in"]], "scale": "0.86 + 0.2*sin(T*1.6 + 0*1.257)", "rotate": [[0, 0], ["off", 0], ["off+0.55", 40, "in"]], "at": 0.0, "in": "pop", "z": "back", "opacity": "step(0, -sin(T*1.6 + 0*1.257))"},
   {"group": [
     {"panel": [440, 122], "in": "none"},
     {"icon": "chat-circle-dots", "size": 70, "x": -160, "fill": "mark", "in": "none"},
     {"text": "Got a sec?", "font": "note", "size": 48, "fit": 280, "x": -108, "anchor": "left", "fill": "type", "in": "none"}],
    "x": [[0, "face_x + 330*cos(T*1.6 + 0*1.257)"], ["off", "face_x + 330*cos(T*1.6 + 0*1.257)"]], "y": [[0, "face_y - 0.62*face_h + 120*sin(T*1.6 + 0*1.257)"], ["off", "face_y - 0.62*face_h + 120*sin(T*1.6 + 0*1.257)"], ["off+0.55", 2200, "in"]], "scale": "0.86 + 0.2*sin(T*1.6 + 0*1.257)", "rotate": [[0, 0], ["off", 0], ["off+0.55", 40, "in"]], "at": 0.0, "in": "pop", "z": "front", "opacity": "step(0, sin(T*1.6 + 0*1.257))"}],
 "sounds": [["pop", 0.0, 0.7], ["stop", "off", 1.0], ["thud", "off+0.5", 0.7]]}
```

## 4. A calendar turns into a boarding pass

- **They say**: "This Friday I'm taking the day off and flying to Lisbon. Let's leave now."
- **Thrown away**: a plane crossing the screen, a globe
- **Lens**: change of shape, then tear. At "day off", the calendar flips over and is a boarding pass. At "leave", the stub comes off.
- **How**: to flip something, shrink `sx` to 0, swap it for something else, and grow it back to 1. With about 0.16 seconds each way, the eye believes that it is the same piece of paper.
- **Shot**: `top`

```json
{"made": "Calendar turns into a boarding pass", "why": "With the day off, the calendar flips into a boarding pass, and at leave the stub is torn off",
 "layers": [
   {"group": [
     {"panel": [400, 440], "in": "none"},
     {"rect": [400, 110], "y": -165, "fill": "accent"},
     {"text": "Fri", "size": 200, "fit": 330, "y": 50, "fill": "type", "in": "none"}],
    "x": 540, "y": 1340, "sx": [[0, 1], ["day off", 1], ["day off+0.16", 0, "in"]], "in": "drop", "until": "day off+0.16"},
   {"group": [
     {"group": [
       {"rect": [600, 380], "radius": 26, "fill": "card", "shadow": "soft"},
       {"rect": [600, 84], "y": -148, "fill": "accent"},
       {"icon": "airplane-tilt", "size": 64, "x": -240, "y": -148, "fill": "onaccent", "in": "none"},
       {"text": "Home", "size": 84, "fit": 210, "x": -180, "y": 20, "fill": "type", "in": "none"},
       {"icon": "arrow-right", "size": 72, "x": -26, "y": 20, "fill": "mark", "in": "none"},
       {"text": "Lisbon", "size": 84, "fit": 240, "x": 144, "y": 20, "fill": "mark", "in": "none"},
       {"rect": [480, 14], "y": 130, "fill": "line"}],
      "x": -110},
     {"group": [
       {"rect": [220, 380], "radius": 26, "fill": "card", "shadow": "soft"},
       {"rect": [220, 84], "y": -148, "fill": "accent2"},
       {"rect": [9, 200], "x": "-70 + i*22", "y": 45, "sx": "0.4 + rand(i)*1.2", "repeat": 7, "fill": "type"}],
      "x": [[0, 300], ["leave", 300], ["leave+0.5", 420, "back"]], "y": [[0, 0], ["leave", 0], ["leave+0.5", 60, "out"]], "rotate": [[0, 0], ["leave", 0], ["leave+0.5", 16, "back"]]},
     {"line": [[190, -180], [190, 180]], "stroke": "ground", "width": 6, "dash": [14, 14], "until": "leave"}],
    "x": 540, "y": 1340, "at": "day off+0.16", "sx": [[0, 0], [0.24, 1, "back"]], "rotate": "2*sin(t*1.6) - 3"}],
 "moves": [{"move": "punch", "at": "leave", "to": 1.1}],
 "sounds": [["paper", 0, 0.7], ["swish", "day off", 0.9], ["ding", "day off+0.3", 0.7], ["rip", "leave", 1.0]]}
```

## 5. Two thermometers in a race

- **They say**: "Boiling water makes it bitter. Cool it to 92 degrees, and it's just right."
- **Thrown away**: a huge 92 degrees
- **Lens**: compare. Two thermometers side by side: one shoots to the top, steams and trembles, the other stops calmly where it should.
- **How**: the mercury is only a very thick line, drawn from 0 to 1 with `trim`. The trembling is a `sin` times an `exp` that fades. The marks and the steam are `repeat`.
- **Shot**: `top`

```json
{"made": "Two thermometers in a race", "why": "Boiling water shoots to the top and steams, while 92 degrees stops exactly where it should",
 "layers": [
   {"group": [
     {"line": [[0, 0], [0, -430]], "stroke": "card", "width": 96},
     {"circle": 84, "fill": "card"},
     {"line": [[0, 0], [0, -430]], "stroke": "#FF4B3A", "width": 52, "trim": [0, [[0, 0.04], ["boiling", 0.1], ["boiling+0.8", 1.0, "out"]]]},
     {"circle": 60, "fill": "#FF4B3A"},
     {"line": [[62, 0], [92, 0]], "stroke": "ink", "width": 7, "y": "-90 - i*56", "repeat": 7}],
    "x": 330, "y": 1590, "rotate": [[0, 0], ["boiling+0.7", 0], ["boiling+0.8", "5*sin(t*55)*exp(-(t-1.2)*1.2)"]], "in": "rise"},
   {"group": [
     {"line": [[0, 0], [0, -430]], "stroke": "card", "width": 96},
     {"circle": 84, "fill": "card"},
     {"line": [[0, 0], [0, -430]], "stroke": "accent", "width": 52, "trim": [0, [[0, 0.04], ["92 degrees", 0.1], ["92 degrees+0.8", 0.8, "out"]]]},
     {"circle": 60, "fill": "accent"},
     {"line": [[62, 0], [92, 0]], "stroke": "ink", "width": 7, "y": "-90 - i*56", "repeat": 7}],
    "x": 720, "y": 1590, "rotate": 0, "in": "rise"},
   {"circle": 34, "fill": "ink/0.35", "x": "330 + (rand(i)-0.5)*150 + 30*sin(t*3+i)", "y": "1090 - t*190", "scale": "0.5 + t*1.1", "opacity": "clamp(1 - t/1.1, 0, 1)", "repeat": 9, "stagger": 0.16, "at": "boiling+0.75", "for": 1.1},
   {"text": "bitter", "font": "note", "size": 62, "x": 330, "y": 1712, "fill": "ink", "at": "bitter", "in": "pop"},
   {"text": "just right", "size": 76, "fit": 420, "x": 720, "y": 1712, "fill": "ink", "at": "just right", "in": "pop"}],
 "moves": [{"move": "shake", "at": "boiling+0.75", "for": 0.5, "much": 14}],
 "sounds": [["riser", "boiling", 0.7], ["zap", "boiling+0.75", 0.8], ["ding", "92 degrees+0.8", 0.9]],
 "grow": 0.8, "dy": -15}
```
