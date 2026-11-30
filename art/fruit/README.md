# Pixel fruit

The fruit are drawn by code. `tools/fruit.py` has a function for each one, which paints its picture at its **art size**: half
its size on the screen, like all the game's art. `tools/make-assets.py` doubles each with no smoothing to
`assets/fruit-<kind>.png`, the only picture of it the game has: the jar, the shelf, the pick cards, the shop and the boards all
show it at that size.

    python3 tools/fruit.py          every fruit on one sheet, tools/shots/fruit.png
    python3 tools/fruit.py lemon    only that one

To change a fruit, change its function and start the game (`tools/make-assets.py` runs first). A function lays down a few
parts (a body, a stem, a leaf, a cut face), each a shape and a ramp of colours; the light is up and to the left, and the
picture's edge is drawn last. It uses only the 29 colours of the screen's palette (`tools/palette/screen.hex`), so the whole
screen's shader shows a fruit exactly as it is drawn.

To draw a fruit by hand, save it in this folder as `<kind>.aseprite` (one frame), in the Apollo palette, every pixel fully solid
or fully clear. A file here is used exactly as it is, in place of the one the code draws; a pixel of any other colour, or half
see-through, stops the script with where the first one is.

The size is fixed by the fruit (`FRUIT_SIZES` in `tools/make-assets.py`), because the merge ladder and each ball's radius depend
on it: a file of another size stops the script with an error.

| Size | Fruit |
| --- | --- |
| 16 x 16 | cherry, apple, blueberry, chili, lemon, prune, seed, gourd, fruitfly, pumpkinseed, goldenapple, raspberry, olive, kumquat, sprig, cranberry |
| 20 x 20 | grape, banana, fig, kiwi, lime, peach, pitaya, pomegranate, slice, snowpear, quince, medlar, plum, persimmon |
| 24 x 24 | orange, coconut, dragonfruit, durian, honeydew, grapefruit |
| 28 x 28 | melon |
| 32 x 32 | watermelon |
| 36 x 36 | pumpkin (Wide: two places on the shelf) |
| 48 x 48 | giantpumpkin (only made by merging two Watermelons) |

A fruit's ball is a little smaller than its square (45% of the side as a radius, the Fruit Fly's 30%), so leave the corners
mostly clear. The Gourd is drawn at its smallest size and grows in the jar by being scaled up. On the shelf a Pumpkin's top is
cut off by the top of the screen, and a Melon's by 2 pixels.

The Lime, the Kiwi, the Grapefruit and the Pitaya are drawn cut open, and the Slice is a wedge of Watermelon. The Medlar is
drawn but not in the game yet (it is held back until it is redesigned).
