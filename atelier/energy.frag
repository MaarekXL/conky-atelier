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
    float rim = pow(1.0 - facing, 2.0);
    vec3 p = place * 2.4;
    for (int i = 0; i < 5; ++i) {
        p += 0.55 * sin(p.zxy * 1.7 + 0.9 * flow + float(i) * 1.3);
        p = p.yzx * 1.22;
    }
    float wave = abs(sin(p.x + 0.7 * p.y + 0.4 * p.z));
    float arc = pow(1.0 - wave, 9.0), haze = pow(1.0 - wave, 2.0);
    float strength = 0.45 + 0.75 * lamp;
    vec3 color = tint * (0.35 + 0.9 * haze + 0.8 * rim) * mix(0.6, 0.6 + lamp, dusk) + dusk * arc * strength;
    float alpha = sheer * clamp(0.22 + 0.45 * haze + arc + 0.65 * rim, 0.0, 1.0);
    FRAGCOLOR = vec4(min(color, vec3(1.0)) * alpha, alpha);
}
