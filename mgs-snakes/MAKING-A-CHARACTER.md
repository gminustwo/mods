# Making a character for Twin Snakes Decomp

Any model of a person, robot or creature on two legs can take Snake's place, if it has a skeleton. It gets Snake's moves and weapons; there is nothing to
animate. This needs Twin Snakes Decomp 2.0.1 or newer.

## What you need

One file with everything in it: a `.glb` (glTF Binary, which Blender and most other programs export) or a `.vrm` (VRoid Studio).

- **A skeleton** with at least hips, upper arms, forearms, hands, thighs, shins and feet, and the mesh bound to it.
- **Standing upright**, in a T-pose or an A-pose.
- **Textures** as PNG or JPEG inside the file. The base color is used; normal, metal and roughness maps are not.
- **About 12,000 triangles at most.** The game can't draw more, so the program thins out a heavier model by itself. That works, but doing it yourself
  looks better.

In Blender: select the mesh and its armature, apply their scale, then *File > Export > glTF 2.0*, format *glTF Binary (.glb)*, with *Skinning* on and
*Compression* off.

## Try it

Make a folder in the game's `mods` folder (MODS > Mods folder opens it), for example `mods/my-robot/`, with your model and a text file `mod.ini`:

```
[mod]
id = my-robot
name = My Robot
author = your name
version = 1.0
kind = character
about = One line about it, at most 70 letters
text = A paragraph for its description. There can be more of these lines.
```

It is on the CHARACTERS page at once, under MODS, and turns around there in the picture. Save the model again and the game takes the new one: on that page
right away, in play at the next area or loaded save.

If something is wrong with the file, the log in `user/logs` says what (lines with `[mods]` or `[game]`).

## If it needs help

These go into the same `mod.ini`, and only if you need them:

```
[character]
model = robot.glb     which file, if there are several
name = THE ROBOT      another name for the CHARACTERS page
scale = 1.1           larger or smaller; 1 gives it legs as long as Snake's
turn = 180            if it runs backwards: degrees to turn it
hands = open          hands are closed around a weapon otherwise

[bones]
hand_left = Bone.014  a bone that is not found by its name
```

The program knows bones by their names: those of VRM files and Mixamo, and usual ones such as `UpperArm.L`, `LeftForeArm` or `thigh_r`. For others, name them
under `[bones]`: `hips`, `spine`, `chest`, `neck`, `head`, and for each side (`_left`, `_right`) `shoulder`, `arm`, `forearm`, `hand`, `thigh`, `shin`,
`foot` and `toes`. Left is the character's own left.

## What to know

- Snake's bones move it, so arms and legs of other lengths than his may not quite reach what he touches.
- Hair, capes and the like stay stiff: they move along with the bone they hang on.
- Cutscenes keep Snake.
- In online co-op, your partner sees your character only if they have the same mod. Otherwise they see Snake.

## Put it on the site

Zip `mod.ini` and the model (the files themselves, not their folder) and [submit it](https://github.com/gminustwo/mods/issues/new?template=submit-mod.yml) with
a picture or two. Only models you made yourself, or may share: say whose work is in it. Models taken from games can't be here.

[Test Dummy](test-dummy) is a small example to look at.
