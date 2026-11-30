import { Entity, Layer, Shape, Sprite, useTime } from "@tsengine/runtime/jsx";

import { kitchenOf, motes } from "./layout.ts";
import { MOTE } from "./theme.ts";

/** The wallpaper's tile, in pixels, and how fast it drifts, in pixels a second: slow enough to be felt more than seen. */
const TILE = 32;
const DRIFT = 5;

interface BackdropProps {
  /** The rent cycle being played (1 the first), which moves the hour in the window on; the title and the settings leave it out. */
  cycle?: number;
  /** Whether the window is on this screen's wall. Off, only its light is: the title's jar stands where the window would be. */
  window?: boolean;
}

/**
 * The backdrop behind every screen: a kitchen. Its wall is drawn by a shader (assets/kitchen.glsl): trellis wallpaper, a window
 * with the sky in it, and the window's light lying across the wall. The hour in the window moves on with each rent cycle, from
 * afternoon through sunset and night to dawn. Where shaders do not run (tests, plain screenshots) the wall is the wallpaper
 * picture the layer holds (Kenney's Pattern Pack Pixel). A few motes of dust rise through the air in front of it, and a wooden
 * counter along the bottom is what the jar stands on. The wallpaper's picture is a tile bigger than the screen each way, so moving
 * it by less than a tile and wrapping shows no seam.
 */
export function Backdrop({ cycle = 1, window = true }: BackdropProps) {
  const time = useTime();
  const shift = Math.floor((time * DRIFT) % TILE);
  return (
    <Entity>
      {/* The wall (assets/kitchen.glsl). Where shaders do not run (tests, screenshots) it is the plain wallpaper the layer holds. */}
      <Layer shader="kitchen.glsl" params={kitchenOf(cycle, window)}>
        <Sprite image="wall.png" x={shift - TILE} y={shift - TILE} />
      </Layer>
      {motes(time).map((m) => (
        <Shape key={m.id} kind="rect" x={m.x} y={m.y} width={2} height={2} color={MOTE[m.shade]} />
      ))}
      <Sprite image="counter.png" />
    </Entity>
  );
}
