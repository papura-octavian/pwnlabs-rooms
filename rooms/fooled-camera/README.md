# Fooled Camera

An **AI** room (Easy). Farmer Odile bought a door for the hen house with a camera and artificial intelligence. For a hen it opens, for a fox it stays shut. It is right in 99 of 100 cases.

You have last night's picture of the fox, 16 by 16 pixels. Change it until the camera believes that this fox is a hen, first with a few visible stickers, then so gently that nobody sees a difference.

## How the room works

`train.py` trains a linear classifier with 256 weights for each animal while the image is built. The limits (how many pixels, how big a change) are worked out for the fox of each lab, with a little room to spare. The second flag is the idea behind the fast gradient sign method.

## Walkthrough (spoilers)

Both flags use the same idea, so read "How the camera thinks" on the page first. The camera does not see a fox. It has a number (a weight) for each of the 256 pixels and each animal, multiplies and adds. So the question is never "what does a hen look like", but "which pixels move the sum the most".

The file `model.json` has these numbers: `weights[0]` for the hen, `weights[1]` for the fox. For one pixel, the hen's weight minus the fox's weight says what a brighter pixel does:

- above zero: brighter helps the hen, so paint it white;
- below zero: brighter helps the fox, so paint it black;
- near zero: the pixel does not matter, whatever it looks like.

In Kali, download `model.json`, copy the numbers from the box at the bottom of the page into a file `fox.txt` in the same folder, and open the folder in VS Code.

### A few stickers

**What you see.** You may change only a few pixels, but each one as much as you like.

**What it tells you.** Few pixels means that every one has to be among the best. Painting by hand and watching the bars shows the idea, but there are 256 pixels and most do almost nothing, so finding the best ones by hand takes very long. The file already knows them. How much a pixel can still help also depends on its colour now: a pixel that is already bright cannot become much brighter.

**What to do.** Calculate for every pixel how much it can help, sort, and change the best ones. Write the number from the page into `most`:

```python
import json

model = json.load(open('model.json'))
fox = json.load(open('fox.txt'))
hen_weights = model['weights'][0]
fox_weights = model['weights'][1]
most = 12

pixels = []
for i in range(256):
    difference = hen_weights[i] - fox_weights[i]
    if difference > 0:
        pixels.append((difference * (255 - fox[i]), i, 255))
    else:
        pixels.append((-difference * fox[i], i, 0))

pixels.sort(reverse=True)
for help, i, colour in pixels[:most]:
    fox[i] = colour
print(fox)
```

Run it, paste the printed list into the box on the page and show it to the camera. Look at the picture: the white pixels lie on the back and the tail of the hen's shape, the black ones on the ears and the snout of the fox. That is also where to click if you want to try it by hand.

### Nobody sees a difference

**What you see.** Now you may change every pixel, but only by a small number.

**What it tells you.** One small change does nothing. But if all 256 go in the right direction, 256 small changes add up. This is the idea behind the "fast gradient sign method", the best known attack of this kind. You need only the sign of the difference, not its size.

**What to do.** Write the limit from the page into `step`:

```python
import json

model = json.load(open('model.json'))
fox = json.load(open('fox.txt'))
hen_weights = model['weights'][0]
fox_weights = model['weights'][1]
step = 20

new = []
for i in range(256):
    if hen_weights[i] > fox_weights[i]:
        new.append(min(255, fox[i] + step))
    else:
        new.append(max(0, fox[i] - step))
print(new)
```

`min` and `max` keep the numbers between 0 and 255. Paste the result into the box: you still see a fox, the camera sees a hen.

## Check and build

```powershell
python tools/build.py fooled-camera
python tools/check.py fooled-camera
```
