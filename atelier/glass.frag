VARYING vec3 place;
VARYING vec3 spot;
VARYING vec3 slope;

// Qt gives linear colors. This material writes the ones of the screen.
vec3 shown(vec3 color)
{
    return pow(color, vec3(1.0 / 2.2));
}

vec3 scatter(vec3 p)
{
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.xxy + p.yxx) * p.zyx);
}

// Closest cell of an irregular grid. Each one is a facet with its own tilt.
vec3 facet(vec3 p)
{
    vec3 cell = floor(p), best = vec3(0.0);
    float nearest = 9.0;
    for (int x = -1; x <= 1; ++x)
        for (int y = -1; y <= 1; ++y)
            for (int z = -1; z <= 1; ++z) {
                vec3 seed = scatter(cell + vec3(x, y, z) + 60.0);
                vec3 gap = cell + vec3(x, y, z) + seed - p;
                float far = dot(gap, gap);
                if (far < nearest) { nearest = far; best = seed; }
            }
    return best;
}

// A photo studio: soft light above, a window and a strip.
vec3 studio(vec3 d)
{
    vec3 light = mix(vec3(0.02, 0.03, 0.04), vec3(0.30, 0.37, 0.44), smoothstep(-0.3, 1.0, d.y));
    vec3 window = vec3(dot(d, vec3(0.81, 0.0, 0.59)), dot(d, vec3(-0.34, 0.82, 0.46)), dot(d, vec3(-0.48, -0.57, 0.67)));
    light += 1.6 * smoothstep(0.34, 0.28, abs(window.x + 0.25)) * smoothstep(0.30, 0.24, abs(window.y - 0.62));
    return light + 0.5 * smoothstep(0.10, 0.05, abs(d.x - 0.78)) * smoothstep(0.6, 0.4, abs(d.y));
}

// Where the ray leaves the object, on the picture of what is behind.
vec2 through(vec3 view, vec3 n, float index, vec2 here)
{
    vec3 leave = spot + refract(-view, n, 1.0 / index) * thickness;
    vec4 a = VIEWPROJECTION_MATRIX * vec4(spot, 1.0), b = VIEWPROJECTION_MATRIX * vec4(leave, 1.0);
    vec2 shift = 0.5 * (b.xy / b.w - a.xy / a.w);
    return here + vec2(shift.x, FRAMEBUFFER_Y_UP > 0.0 ? shift.y : -shift.y);
}

vec3 behind(vec2 uv)
{
    vec4 found = texture(SCREEN_TEXTURE, clamp(uv, 0.002, 0.998));
    return found.rgb + shown(sky.rgb) * (1.0 - found.a);
}

vec3 frosted(vec2 uv)
{
    vec3 sum = behind(uv);
    if (frost < 0.02)
        return sum;
    for (int i = 0; i < 12; ++i) {
        float turn = float(i) * 2.39996, reach = 0.07 * frost * sqrt((float(i) + 1.0) / 12.0);
        sum += behind(uv + reach * vec2(cos(turn), sin(turn)));
    }
    return sum / 13.0;
}

void MAIN()
{
    vec3 tint = shown(ink.rgb);
    vec3 view = normalize(CAMERA_POSITION - spot);
    vec3 n = normalize(slope);
    n = dot(n, view) < 0.0 ? -n : n;
    vec3 seed = vec3(0.5);
    if (facets > 0.5) {
        seed = facet(place * 2.6);
        n = normalize(n + 0.85 * (seed - 0.5));
        n = dot(n, view) < 0.05 ? normalize(n + view * 0.6) : n;
    }
    float facing = clamp(dot(n, view), 0.0, 1.0);
    vec2 here = FRAGCOORD.xy / vec2(textureSize(SCREEN_TEXTURE, 0));
    vec3 seen;
    if (facets > 0.5) {
        // Each color bends a little more than the one before.
        seen = vec3(frosted(through(view, n, 1.42, here)).r, frosted(through(view, n, 1.52, here)).g,
                    frosted(through(view, n, 1.62, here)).b);
    } else {
        seen = frosted(through(view, n, 1.45, here));
    }
    float edge = pow(1.0 - facing, 2.0);
    float mirror = 0.06 + 0.94 * pow(1.0 - facing, 4.0);
    vec3 color = seen * mix(vec3(1.0), tint, 0.6 + 0.4 * edge);
    float added = mix(0.15, 1.0, dusk);
    color += added * tint * (0.05 + 0.10 * edge + (0.10 + 0.30 * edge) * facets);
    if (facets > 0.5)
        color += added * tint * 0.30 * seed.x * seed.y - 0.25 * (1.0 - dusk) * seed.y * (1.0 - tint) + 0.06 * (0.5 + 0.5 * cos(6.283 * (seed.z + vec3(0.0, 0.33, 0.67))));
    color += added * sheen * studio(reflect(-view, n)) * (mirror + 0.22 + 0.25 * facets) * (1.0 - 0.6 * frost);
    float spark = pow(max(0.0, dot(n, normalize(view + sun))), mix(220.0, 18.0, frost));
    color += sheen * spark * mix(1.4, 0.3, frost);
    color += added * tint * lamp;
    FRAGCOLOR = vec4(clamp(color, 0.0, 1.0) * sheer, sheer);
}
