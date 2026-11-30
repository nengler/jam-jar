// The liquid pooled in the jar (lime juice, coconut milk), as its layer is laid over what is behind it. The layer holds two plain
// rectangles, the liquid and the lighter line along its top; this makes them move: the surface rocks, the liquid darkens toward
// the floor, bubbles rise through it, and light plays just under the surface. The colours are the rectangles' own, lightened or
// darkened, so it needs no telling which liquid it is. Drawn by the art's pixels (two game pixels square). Where shaders do not
// run the two rectangles show as they are.
//
// params[0] is the surface and params[1] the jar's floor, as y in game pixels; params[2] and params[3] its left and right walls.

float hash1(float n) {
  return fract(sin(n * 127.1) * 43758.5453);
}

vec4 effect(vec2 uv) {
  vec2 q = floor(place / 2.0);
  float top = floor(params[0] / 2.0);
  float bottom = floor(params[1] / 2.0);
  // The surface rocks by a pixel either way, in two swells that cross.
  float wave = floor(sin(q.x * 0.33 + time * 2.1) * 0.8 + sin(q.x * 0.12 - time * 1.2) * 0.7 + 0.5);
  // Read the rectangles a little higher or lower, but never from under the floor, where there is nothing.
  float from = min(q.y - wave, bottom - 1.0);
  vec4 c = texture(image, uvOf(vec2(q.x * 2.0 + 1.0, from * 2.0 + 1.0)));
  if (c.a == 0.0) return vec4(0.0);
  float depth = from - top;
  float deep = max(1.0, bottom - top);
  vec3 rgb = c.rgb;
  if (depth >= 1.0) {
    // Darker toward the floor.
    rgb *= 1.0 - 0.3 * smoothstep(0.0, 1.0, depth / deep);
    // Light under the surface: short bright dashes that drift along it.
    if (depth < 4.0 && sin(q.x * 0.7 + time * 1.6 + depth * 1.9) > 0.86) rgb = mix(rgb, vec3(1.0), 0.22);
    // Bubbles: one to a column of five pixels, each rising at its own pace and swaying, gone when it reaches the top.
    float column = floor(q.x / 5.0);
    float pace = 5.0 + hash1(column) * 9.0;
    float rise = mod(time * pace + hash1(column + 40.0) * 60.0, deep + 24.0);
    vec2 bubble = vec2(column * 5.0 + 2.0 + floor(sin(time * 2.0 + column) * 1.2 + 0.5), bottom - 1.0 - rise);
    if (hash1(column + 9.0) > 0.45 && q == floor(bubble) && q.y > top + 1.0) rgb = mix(rgb, vec3(1.0), 0.55);
  }
  return vec4(rgb, c.a);
}
