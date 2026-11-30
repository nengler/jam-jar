import { Collider, Entity, Flex, Layer, Shape, Sprite } from "@tsengine/runtime/jsx";

import { Frame } from "./Coach.tsx";
import { Fruit } from "./Fruit.tsx";
import { blastParams } from "./layout.ts";
import { Peg } from "./Peg.tsx";
import { JAR, PULSE, RIM, TILT_PULL, bossNow, jarHeld, lean, surface, type FruitReport, type Run } from "./rules/jar.ts";
import { JUICE } from "./theme.ts";

/** The jar's pictures reach this far outside its walls and above its glass, which starts this far above the rim. */
const JAR_MARGIN = 12;
const JAR_NECK = 32;

interface JarProps {
  run: Run;
  /** What each fruit says of itself each step (where it is, how fast, what it touches), for the run's next step. */
  onReport: (report: FruitReport) => void;
  /** How far above its place the jar's pictures are drawn, as it falls into place when a run begins. Its walls and floor do not move. */
  lift?: number;
  /** How far the jar is drawn leaning, in radians, while it tilts over or back (the play screen eases it); the run's lean otherwise. */
  angle?: number;
  /** How far apart the jar's colours are split this instant, in pixels: a big score knocking it (the play screen). */
  split?: number;
}

/**
 * The jar and the fruit in it, where the rules say the jar is (`JAR`): its back (the tinted inside and the glass walls) behind
 * the fruit, its front (shine and fill line) over them, and the solid walls and floor the fruit's balls are stopped by. The
 * play screen draws a run in it, and the title a run that plays itself. The whole of it is one layer drawn through a shader
 * (assets/blast.glsl): a blast sends a ripple out through the jar and its fruit, and a big score splits its colours for an
 * instant. Where shaders do not run the layer is drawn as it is.
 */
export function Jar({ run, onReport, lift = 0, angle: drawn, split = 0 }: JarProps) {
  const angle = drawn ?? lean(run);
  const x = JAR.left - JAR_MARGIN;
  const y = RIM - JAR_NECK - JAR_MARGIN;
  const width = JAR.right - JAR.left;
  const top = surface(run);
  const pull = bossNow(run) === "tilt" ? TILT_PULL : 0;
  // Between turns the whole pile is held still (`jarHeld`): from the end of the settle until the next drop.
  const held = jarHeld(run);
  const liquid = run.lime && run.milk ? "both" : run.milk ? "milk" : "lime";
  return (
    <Layer shader="blast.glsl" params={blastParams(run.effects.filter((e) => e.kind === "boom"), angle, JAR.right, JAR.floor, split)}>
      {/* The jar's pictures turn about its low corner when it leans (the Tilted jar). Its walls, floor and fruit do not: they
          are moved in the jar's own frame, where the walls stand straight, and each fruit is drawn where the lean puts it. */}
      <Entity x={JAR.right} y={JAR.floor} rotation={angle}>
        <Entity x={-JAR.right} y={-JAR.floor - lift}>
          {/* In a box as big as its picture, so the tutorial's frame (when the jar is picked out) goes round the picture. */}
          <Flex x={x} y={y}>
            <Sprite image="jar-back.png" />
            <Frame id="jar" pad={-4} />
          </Flex>
          {/* The liquid pooled at the bottom, behind the fruit, with a lighter line along its surface: two plain rectangles, which
              a shader sets moving (assets/liquid.glsl: the surface rocks, bubbles rise). */}
          {run.juice > 0 && (
            <Layer shader="liquid.glsl" params={[top, JAR.floor, JAR.left, JAR.right]}>
              <Shape kind="rect" x={JAR.left} y={top} width={width} height={run.juice} color={JUICE[liquid].body} />
              <Shape kind="rect" x={JAR.left} y={top} width={width} height={2} color={JUICE[liquid].top} />
            </Layer>
          )}
        </Entity>
      </Entity>
      {/* The floor and two walls, tall enough that nothing pops over them. */}
      <Collider x={JAR.left - 8} y={JAR.floor} width={width + 16} height={16} solid />
      <Collider x={JAR.left - 16} y={0} width={16} height={JAR.floor + 16} solid />
      <Collider x={JAR.right} y={0} width={16} height={JAR.floor + 16} solid />
      {bossNow(run) === "peg" && <Peg />}
      {/* The Flip jar's lid: a plank across the rim that the pile falls to when its gravity turns over. */}
      {bossNow(run) === "flip" && <Collider x={JAR.left - 8} y={RIM - 16} width={width + 16} height={16} solid />}
      {bossNow(run) === "flip" && <Sprite image="shelf.png" x={(JAR.left + JAR.right) / 2 - 104} y={RIM - 12} />}
      {run.fruits.map((f) => (
        <Fruit
          key={f.id}
          id={f.id}
          kind={f.kind}
          r={f.r}
          x0={f.x0}
          y0={f.y0}
          rotten={f.rotten}
          honeyed={f.honeyed}
          pickled={f.pickled}
          frozen={f.frozen}
          held={held}
          plunging={(f.plunging ?? 0) > 0}
          surface={run.lime ? top : JAR.floor + 100}
          wetTop={run.juice > 0 ? top : null}
          wetColour={JUICE[liquid].body}
          wetLine={JUICE[liquid].top}
          pull={pull}
          flipped={run.flipped}
          lean={angle}
          lit={f.lit && Math.floor(f.fuse * 20) % 2 === 0}
          glaze={f.glaze}
          glow={f.pulseDelay > 0 ? 0 : f.pulse / PULSE}
          kicks={f.kicks}
          kickX={f.kickX}
          kickY={f.kickY}
          onReport={onReport}
        />
      ))}
      <Entity x={JAR.right} y={JAR.floor} rotation={angle}>
        {/* The glass in front: its drawn shine, with a glint that runs down it now and then (assets/glass.glsl). */}
        <Sprite image="jar-front.png" shader="glass.glsl" x={x - JAR.right} y={y - JAR.floor - lift} />
      </Entity>
    </Layer>
  );
}
