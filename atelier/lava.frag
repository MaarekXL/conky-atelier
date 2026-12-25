VARYING vec3 place;
VARYING vec3 spot;
VARYING vec3 slope;

float grain(vec3 p)
{
    p = fract(p * 0.1031);
    p += dot(p, p.zyx + 31.32);
    return fract((p.x + p.y) * p.z);
}

float noise(vec3 p)
{
    p += 70.0;
    vec3 cell = floor(p), f = p - cell;
    f = f * f * (3.0 - 2.0 * f);
    vec4 low = vec4(grain(cell), grain(cell + vec3(1, 0, 0)), grain(cell + vec3(0, 1, 0)), grain(cell + vec3(1, 1, 0)));
    vec4 high = vec4(grain(cell + vec3(0, 0, 1)), grain(cell + vec3(1, 0, 1)), grain(cell + vec3(0, 1, 1)), grain(cell + vec3(1, 1, 1)));
    vec4 level = mix(low, high, f.z);
    vec2 side = mix(level.xz, level.yw, f.x);
    return mix(side.x, side.y, f.y);
}

// Dark plates float on a hot flow. The lights of the scene shine on the plates only.
void MAIN()
{
    vec3 p = place * 1.9;
    vec3 drift = vec3(noise(p + 0.10 * flow), noise(p.yzx - 0.08 * flow + 7.0), noise(p.zxy + 0.06 * flow + 13.0)) - 0.5;
    p += 1.5 * drift;
    float plate = 0.62 * noise(p * 1.3) + 0.38 * noise(p * 3.1 + 5.0);
    float crack = 1.0 - smoothstep(0.0, 0.075, abs(plate - 0.5));
    float pool = smoothstep(0.66, 0.80, plate);
    float heat = clamp(max(crack * (0.55 + 0.45 * noise(p * 2.0 - 0.25 * flow)), pool), 0.0, 1.0);
    float rough = noise(p * 9.0);
    vec3 glow = mix(ink.rgb * vec3(0.55, 0.22, 0.18), ink.rgb, smoothstep(0.1, 0.55, heat));
    glow = mix(glow, ink.rgb * 0.6 + vec3(0.40, 0.30, 0.05), smoothstep(0.62, 1.0, heat));
    BASE_COLOR = vec4(mix(vec3(0.018, 0.013, 0.012) + 0.022 * rough, vec3(0.02), heat), sheer);
    EMISSIVE_COLOR = glow * heat * (0.25 + 1.1 * lamp);
    METALNESS = 0.0;
    ROUGHNESS = 0.9;
    SPECULAR_AMOUNT = 0.1;
}
