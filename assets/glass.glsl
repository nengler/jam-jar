// The jar's glass, in front of the fruit: its shine and its rim, with a glint that runs down them every few seconds, as light
// does on glass when anything in the room moves. Only the picture's own pixels are touched, and by the art's pixels (two image
// pixels square), so it is the drawn shine brightening and not a glow laid over it. Where shaders do not run the picture shows
// as it is.

vec4 effect(vec2 uv) {
  vec4 c = texture(image, uv);
  if (c.a == 0.0) return c;
  vec2 size = vec2(textureSize(image, 0));
  vec2 q = floor((uv * size - region.xy) / 2.0);
  // A band from the top left to the bottom right, crossing in the first fifth of every seven seconds; a fainter one follows it.
  float t = fract(time / 7.0);
  float along = (q.x + q.y) / ((region.z + region.w) / 2.0);
  float d = along - t * 5.0;
  float band = abs(d) < 0.05 ? 0.7 : (d < -0.09 && d > -0.13 ? 0.35 : 0.0);
  return vec4(mix(c.rgb, vec3(0.92, 0.93, 0.91), band), c.a);
}
