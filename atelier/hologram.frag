VARYING vec3 place;
VARYING vec3 spot;
VARYING vec3 slope;

// Qt gives linear colors. This material writes the ones of the screen.
vec3 shown(vec3 color)
{
    return pow(color, vec3(1.0 / 2.2));
}

void MAIN()
{
    vec3 tint = shown(ink.rgb);
    float facing = abs(dot(normalize(slope), normalize(CAMERA_POSITION - spot)));
    float rim = pow(1.0 - facing, 1.6);
    // Lines follow the scene, not the object. They fade when a pixel holds more than one.
    float row = spot.y / 3.2 - 0.6 * flow;
    float wide = fwidth(row);
    float line = mix(smoothstep(0.25, 0.75, 0.5 + 0.5 * cos(6.283 * row)), 0.5, smoothstep(0.3, 0.8, wide));
    // A bright band climbs from time to time, and the light is never quite steady.
    float sweep = fract(place.y * 0.22 + 0.5 - 0.17 * flow);
    float band = smoothstep(0.86, 0.98, sweep) * smoothstep(1.0, 0.98, sweep);
    float beat = 0.94 + 0.04 * sin(flow * 23.0) + 0.02 * sin(flow * 61.0);
    float light = (0.10 + 0.85 * rim + 0.26 * line + 0.35 * band) * beat;
    vec3 color = tint * mix(0.70, 0.75 + 0.9 * lamp, dusk) + dusk * vec3(0.35 * rim * rim + 0.25 * band);
    float alpha = sheer * clamp(light * (0.55 + 0.6 * lamp), 0.0, 1.0);
    FRAGCOLOR = vec4(min(color, vec3(1.0)) * alpha, alpha);
}
