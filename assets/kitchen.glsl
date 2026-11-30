// The kitchen wall behind the title, the settings and the game, drawn afresh every frame: trellis wallpaper, a window with the
// sky in it, and the window's light lying across the wall. Nothing here is a picture. It is drawn by the art's pixels (two
// game pixels square), in the art's colours or between two of them; the whole screen's shader (screen.glsl) then puts every
// pixel on the palette, so a sky that fades from one colour to the next comes out as a dither.
//
// params[0]    the hour, 0 to 1 round the clock: 0 afternoon, 0.2 sunset, 0.4 dusk, 0.6 night, 0.8 dawn. The play screen moves it
//              on a fifth with each rent cycle.
// params[1,2]  the window's top left corner, in art pixels (a corner off the screen: no window, only its light).
// params[3,4]  the top left corner of the patch of light the window throws on the wall, in art pixels.

const vec2 PANE = vec2(58.0, 62.0);

float hash2(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise2(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash2(i), hash2(i + vec2(1.0, 0.0)), f.x), mix(hash2(i + vec2(0.0, 1.0)), hash2(i + vec2(1.0, 1.0)), f.x), f.y);
}

vec3 hex(int r, int g, int b) {
  return vec3(float(r), float(g), float(b)) / 255.0;
}

// The sky's colour at the top and at the horizon, for each of the five hours; the hours between are mixed.
vec3 skyTop(int i) {
  if (i == 0) return hex(60, 94, 139);
  if (i == 1) return hex(64, 39, 81);
  if (i == 2) return hex(23, 32, 56);
  if (i == 3) return hex(9, 10, 20);
  return hex(37, 58, 94);
}

vec3 skyLow(int i) {
  if (i == 0) return hex(115, 190, 211);
  if (i == 1) return hex(218, 134, 62);
  if (i == 2) return hex(122, 54, 123);
  if (i == 3) return hex(23, 32, 56);
  return hex(222, 158, 65);
}

// How strong the light on the wall is at each hour, and its colour.
float lightOf(int i) {
  if (i == 0) return 1.0;
  if (i == 1) return 0.8;
  if (i == 2) return 0.3;
  if (i == 3) return 0.45;
  return 0.7;
}

vec3 lightColour(int i) {
  if (i == 0) return hex(60, 94, 139);
  if (i == 1) return hex(122, 72, 65);
  if (i == 2) return hex(64, 39, 81);
  if (i == 3) return hex(37, 58, 94);
  return hex(122, 72, 65);
}

// What is seen through the glass at a point of the pane (0,0 its top left), at an hour.
vec3 outside(vec2 p, float hour) {
  float h = fract(hour) * 5.0;
  int a = int(floor(h));
  int b = int(mod(float(a) + 1.0, 5.0));
  float f = smoothstep(0.0, 1.0, fract(h));
  float down = clamp(p.y / PANE.y, 0.0, 1.0);
  vec3 c = mix(mix(skyTop(a), skyTop(b), f), mix(skyLow(a), skyLow(b), f), down * down);

  // How dark it is: stars and lit windows come out with it.
  float night = clamp(1.0 - abs(fract(hour) - 0.6) / 0.22, 0.0, 1.0);
  if (night > 0.0 && p.y < PANE.y - 16.0) {
    float star = hash2(floor(p));
    if (star > 0.985 - 0.01 * night && sin(time * (0.6 + star * 3.0) + star * 90.0) > -0.5) c = hex(235, 237, 233);
  }

  // The sun goes down through the afternoon and the sunset, and comes up at dawn; the moon crosses the night.
  float day = fract(hour + 0.2);
  vec2 sun = vec2(14.0 + day * 60.0, 10.0 + abs(day - 0.2) * 150.0);
  if (day < 0.5 && length(p - sun) < 5.5) c = fract(hour) > 0.1 && fract(hour) < 0.5 ? hex(232, 193, 112) : hex(235, 237, 233);
  vec2 moon = vec2(44.0 - (fract(hour) - 0.6) * 60.0, 14.0 + abs(fract(hour) - 0.6) * 60.0);
  if (night > 0.0 && length(p - moon) < 4.5 && length(p - moon - vec2(2.0, -1.0)) > 4.0) c = hex(235, 237, 233);

  // Clouds drifting across, lit from under at sunset and at dawn.
  float cloud = noise2(vec2(p.x * 0.07 + time * 0.02, p.y * 0.22 + 3.0)) * (1.0 - night * 0.8);
  if (cloud > 0.62 && p.y > 8.0 && p.y < 34.0) c = mix(c, mix(skyLow(a), skyLow(b), f), 0.55) + 0.12;

  // Roofs across the foot of the window, with chimneys; at night a window or two is lit in them.
  float roof = PANE.y - 9.0 - floor(noise2(vec2(floor(p.x / 9.0), 4.0)) * 9.0);
  float chimney = mod(floor(p.x / 9.0), 3.0) == 1.0 && mod(p.x, 9.0) > 5.0 && mod(p.x, 9.0) < 8.0 ? 4.0 : 0.0;
  if (p.y >= roof - chimney) {
    c = mix(hex(37, 58, 94), hex(16, 20, 31), clamp(night + 0.35, 0.0, 1.0));
    vec2 cell = floor(vec2(p.x / 5.0, (p.y - roof) / 4.0));
    if (night > 0.3 && p.y > roof + 1.0 && mod(p.x, 5.0) > 1.0 && mod(p.x, 5.0) < 4.0 && mod(p.y - roof, 4.0) > 1.0 && hash2(cell + 7.0) > 0.8) c = hex(222, 158, 65);
  }
  return c;
}

vec4 effect(vec2 uv) {
  vec4 under = texture(image, uv);
  vec2 q = floor(place / 2.0);
  float hour = params[0];
  vec2 window = param2(1);
  vec2 patch = param2(3);
  float h = fract(hour) * 5.0;
  int a = int(floor(h));
  int b = int(mod(float(a) + 1.0, 5.0));
  float f = smoothstep(0.0, 1.0, fract(h));

  // The wall: dark paper with a trellis on it, each line of the trellis a row of dots; below the rail, plain and darker.
  vec3 c = hex(23, 32, 56);
  float lattice = min(mod(q.x + q.y, 16.0), mod(q.x - q.y, 16.0));
  if (lattice < 1.0 && mod(q.x, 2.0) < 1.0) c = hex(37, 58, 94);
  if (mod(q.x + 8.0, 16.0) < 1.0 && mod(q.y, 16.0) < 1.0) c = hex(60, 94, 139);
  if (q.y > 132.0) c = hex(16, 20, 31);
  if (q.y == 132.0 || q.y == 133.0) c = hex(37, 58, 94);
  if (q.y > 133.0 && mod(q.x, 24.0) < 1.0) c = hex(23, 32, 56);

  // The window's light on the wall: the window's own shape, slid down and leaning, with the bars' shadow across it. It
  // breathes a little, as light through moving cloud does.
  vec2 at = q - patch;
  vec2 lit = vec2(at.x + at.y * 0.55, at.y / 1.25);
  if (lit.x > 0.0 && lit.x < PANE.x && lit.y > 0.0 && lit.y < PANE.y) {
    bool bar = abs(lit.x - PANE.x / 2.0) < 2.0 || abs(lit.y - PANE.y / 2.0) < 1.5;
    float edge = min(min(lit.x, PANE.x - lit.x), min(lit.y, PANE.y - lit.y)) / 5.0;
    float strength = mix(lightOf(a), lightOf(b), f) * (0.85 + 0.15 * sin(time * 0.4)) * clamp(edge, 0.0, 1.0);
    if (!bar) c = mix(c, c + mix(lightColour(a), lightColour(b), f) * 0.5, strength);
  }

  // The window: a wooden frame, four panes, a sill, and its shadow under the sill.
  vec2 w = q - window;
  vec2 inner = w - 4.0;
  if (w.x >= -3.0 && w.x < PANE.x + 11.0 && w.y >= PANE.y + 8.0 && w.y < PANE.y + 14.0) {
    // The sill, wider than the frame, a line of light along its top; and the dark under it.
    c = w.y < PANE.y + 9.0 ? hex(231, 213, 179) : w.y < PANE.y + 12.0 ? hex(173, 119, 87) : hex(16, 20, 31);
  } else if (w.x >= 0.0 && w.x < PANE.x + 8.0 && w.y >= 0.0 && w.y < PANE.y + 8.0) {
    bool pane = inner.x >= 0.0 && inner.x < PANE.x && inner.y >= 0.0 && inner.y < PANE.y;
    bool bar = abs(inner.x - PANE.x / 2.0) < 1.5 || abs(inner.y - PANE.y / 2.0) < 1.5;
    if (pane && !bar) {
      c = outside(inner, hour);
      // The glass: a streak of reflection across one pane.
      if (abs(inner.x - inner.y * 0.5 - 6.0) < 1.5 && inner.y < PANE.y / 2.0 - 3.0) c = mix(c, vec3(1.0), 0.18);
    } else {
      // The frame: lit along its top and left, dark along its bottom and right, and inside each pane's edge.
      c = hex(173, 119, 87);
      if (w.x < 1.0 || w.y < 1.0) c = hex(192, 148, 115);
      if (w.x >= PANE.x + 7.0 || w.y >= PANE.y + 7.0) c = hex(122, 72, 65);
      if (pane) c = hex(122, 72, 65);
    }
  }
  return vec4(c, under.a);
}
