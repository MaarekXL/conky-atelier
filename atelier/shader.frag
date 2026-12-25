VARYING vec2 at;

// Moving pictures of the Shader object. Only the clouds, the sea and the plasma hide what is behind them.
// at goes from the bottom left to the top right. grid counts the pixels of a pixel art drawing, or is zero.

float grain(vec2 p)
{
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float noise(vec2 p)
{
    vec2 cell = floor(p), f = p - cell;
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(grain(cell), grain(cell + vec2(1, 0)), f.x), mix(grain(cell + vec2(0, 1)), grain(cell + vec2(1, 1)), f.x), f.y);
}

float cloud(vec2 p)
{
    float sum = 0.0, part = 0.5;
    for (int i = 0; i < 5; ++i) {
        sum += part * noise(p);
        p = mat2(1.6, 1.2, -1.2, 1.6) * p + 7.3;
        part *= 0.5;
    }
    return sum;
}

vec4 over(vec3 color, float alpha)
{
    alpha = clamp(alpha, 0.0, 1.0);
    return vec4(clamp(color, 0.0, 1.0) * alpha, alpha);
}

vec4 aurora(vec2 p)
{
    vec3 light = vec3(0.0);
    for (int i = 0; i < 3; ++i) {
        float k = float(i), drift = flow * (0.05 + 0.02 * k);
        float base = 0.30 + 0.16 * k + 0.20 * (noise(vec2(p.x * 1.4 + drift + 9.0 * k, 0.35 * flow * 0.2 + k)) - 0.5);
        float high = p.y - base;
        float rays = 0.35 + 0.65 * noise(vec2(p.x * (16.0 + 7.0 * k) - 4.0 * drift, flow * 0.25 + 5.0 * k));
        float curtain = smoothstep(-0.03, 0.02, high) * exp(-max(high, 0.0) * (7.5 - 3.5 * level));
        float patchy = smoothstep(0.25, 0.75, noise(vec2(p.x * 1.1 - drift * 1.7 + 3.0 * k, 4.0 + k)));
        vec3 tint = mix(ink, ink.zxy, clamp(high * 2.6 + 0.12 * k, 0.0, 1.0));
        light += tint * curtain * rays * patchy;
    }
    light *= 0.45 + 0.9 * level;
    float alpha = max(light.x, max(light.y, light.z));
    return over(light / max(alpha, 0.001), alpha);
}

vec4 clouds(vec2 p)
{
    vec3 sky = mix(mix(ink, vec3(1.0), 0.62), ink, smoothstep(0.0, 0.95, at.y));
    vec2 q = vec2(p.x * 1.5 + flow * 0.02, p.y * 2.6);
    float thick = cloud(q + 0.35 * cloud(q * 1.7 + 3.0));
    float cover = 0.60 - 0.18 * level - 0.10 * (0.5 - at.y);
    float body = smoothstep(cover, cover + 0.07, thick);
    float lit = clamp(0.5 + 3.2 * (thick - cloud(q + vec2(-0.10, 0.16) + 0.35 * cloud(q * 1.7 + 3.0))), 0.0, 1.0);
    vec3 puff = mix(mix(ink, vec3(1.0), 0.45), vec3(1.0), smoothstep(0.30, 0.62, lit));
    return vec4(mix(sky, puff, body), 1.0);
}

vec4 stars(vec2 p)
{
    vec2 q = p - vec2(0.0, 0.5);
    float sum = 0.0, warm = 0.0;
    float turn = atan(q.y, q.x), far = length(q) + 0.001;
    for (int i = 0; i < 3; ++i) {
        float k = float(i), lanes = 60.0 + 50.0 * k;
        float lane = floor((turn / 6.28318 + 0.5) * lanes);
        float seed = grain(vec2(lane, 11.0 * k + 3.0));
        if (grain(vec2(lane, 77.0 + k)) > 0.35 + 0.65 * level) continue;
        float along = fract(seed * 7.0 + flow * 0.16 * (0.4 + seed));
        float place = along * along * 1.3;
        float side = abs(fract((turn / 6.28318 + 0.5) * lanes) - 0.5) * 6.28318 * far / lanes;
        float tail = 0.006 + place * (0.03 + 0.30 * level);
        float dash = smoothstep(place - tail, place, far) * step(far, place + 0.004);
        float dot = dash * smoothstep(0.0012 + 0.003 * place, 0.0, side) * smoothstep(0.0, 0.25, along);
        sum += dot;
        warm += dot * step(0.7, seed);
    }
    return over(mix(vec3(1.0), ink, 0.35 + 0.65 * clamp(warm, 0.0, 1.0)), sum);
}

vec4 rain(vec2 p)
{
    float sum = 0.0;
    for (int i = 0; i < 3; ++i) {
        float k = float(i), size = 26.0 + 20.0 * k;
        vec2 q = vec2(p.x + 0.10 * p.y, p.y) * vec2(size, 2.2 + 0.9 * k);
        float lane = floor(q.x), seed = grain(vec2(lane, 5.0 + k));
        q.y += flow * (3.4 - 0.7 * k) * (0.8 + 0.4 * seed) + 9.0 * seed;
        float drop = grain(vec2(lane, floor(q.y) + 31.0 * k));
        float inside = fract(q.y), edge = abs(fract(q.x) - 0.5);
        sum += step(drop, 0.15 + 0.75 * level) * smoothstep(0.0, 0.05, inside) * smoothstep(0.42, 0.05, inside)
            * smoothstep(0.16, 0.04, edge) * (0.75 - 0.18 * k);
    }
    return over(mix(ink, vec3(1.0), 0.25), sum);
}

// Snow and petals: one flake in some of the cells of three layers.
vec4 falling(vec2 p, bool petals)
{
    vec4 sum = vec4(0.0);
    for (int i = 0; i < 3; ++i) {
        float k = float(i), size = 5.0 + 3.0 * k;
        vec2 q = p * size;
        q.y += flow * (petals ? 0.55 : 0.75) * (1.0 + 0.15 * k);
        q.x += (petals ? 0.45 * flow : 0.0) + 0.35 * sin(0.7 * flow + q.y * 0.9 + 2.0 * k);
        vec2 cell = floor(q);
        float seed = grain(cell + 17.0 * k), other = grain(cell + 53.0 + k);
        if (seed > 0.18 + 0.55 * level) continue;
        vec2 near = fract(q) - 0.5 - 0.5 * (vec2(other, fract(other * 13.0)) - 0.5);
        float shape;
        vec3 color = mix(ink, vec3(1.0), 0.75);
        if (petals) {
            float turn = 6.28 * other + flow * (0.8 + seed * 4.0);
            near = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * near;
            near.y /= 0.35 + 0.65 * abs(sin(flow * 1.3 + 6.28 * other));
            float wide = 0.075 * (1.0 - 0.9 * near.x);
            shape = length(vec2(near.x / 0.15, near.y / wide)) + 0.35 * smoothstep(0.05, 0.0, abs(near.y)) * smoothstep(0.05, 0.15, near.x);
            shape = smoothstep(1.05, 0.90, shape);
            color = mix(ink, vec3(1.0), 0.15 + 0.5 * clamp(0.5 + near.x * 4.0, 0.0, 1.0));
        } else {
            shape = smoothstep(0.10 + 0.05 * other, 0.03, length(near));
        }
        float alpha = shape * (1.0 - 0.22 * k);
        sum = vec4(color * alpha, alpha) + sum * (1.0 - alpha);
    }
    return sum;
}

vec4 waves(vec2 p)
{
    vec3 color = mix(ink, vec3(1.0), 0.55);
    for (int i = 0; i < 7; ++i) {
        float k = float(i) / 6.0;
        float top = 0.98 - 0.92 * pow(k, 0.82);
        float swell = (0.010 + 0.035 * k) * (0.5 + 1.3 * level);
        float speed = flow * (0.35 + 0.35 * k);
        float edge = top + swell * (sin(p.x * (15.0 - 9.0 * k) + speed + 2.1 * float(i))
                                    + 0.5 * sin(p.x * (27.0 - 15.0 * k) - 1.3 * speed + float(i)));
        if (p.y < edge) {
            color = mix(mix(ink, vec3(1.0), 0.38 * (1.0 - k)), ground, 0.62 * k);
            float foam = smoothstep(0.012 + 0.012 * k, 0.0, edge - p.y);
            color = mix(color, vec3(1.0), 0.65 * foam);
        }
    }
    return vec4(color, 1.0);
}

vec4 fire(vec2 p)
{
    vec2 q = vec2(p.x * 3.2, p.y * 2.0 - flow * 0.85);
    float shape = cloud(q + vec2(0.45 * noise(q * 1.7 + flow * 0.3), 0.0));
    float tall = p.y / (0.22 + 0.85 * level);
    // In a narrow frame the flames join at the top. In a wide one they fill the whole width.
    float side = abs(at.x - 0.5) * 2.0, narrow = 1.0 - smoothstep(0.95, 1.4, ratio);
    float heat = clamp(1.55 * shape + 0.35 - 1.05 * tall - narrow * side * side * (0.75 + 1.6 * p.y), 0.0, 1.0);
    vec3 color = mix(ink * vec3(0.55, 0.25, 0.25), ink, smoothstep(0.12, 0.42, heat));
    color = mix(color, mix(ink, vec3(1.0, 0.95, 0.55), 0.8), smoothstep(0.42, 0.78, heat));
    vec2 ember = vec2(p.x * 22.0 + 0.8 * sin(p.y * 9.0 + flow), p.y * 10.0 - flow * 2.2);
    float spark = step(0.965, grain(floor(ember))) * smoothstep(0.35, 0.1, length(fract(ember) - 0.5)) * smoothstep(1.0, 0.3, p.y);
    return over(mix(color, mix(ink, vec3(1.0), 0.5), spark), max(smoothstep(0.10, 0.34, heat), spark));
}

vec4 plasma(vec2 p)
{
    vec2 q = p * (2.2 + 3.0 * level);
    for (int i = 0; i < 4; ++i) {
        q += 0.62 * sin(q.yx * 1.6 + 0.45 * flow + float(i) * vec2(1.7, 2.3));
        q = mat2(0.8, 0.6, -0.6, 0.8) * q * 1.12;
    }
    float wave = 0.5 + 0.5 * sin(q.x + q.y), other = 0.5 + 0.5 * sin(1.3 * q.x - 0.7 * q.y + 1.5);
    vec3 color = mix(ground, ink, wave);
    color = mix(color, ink.zxy, 0.55 * other * other);
    return vec4(color + 0.22 * pow(wave * other, 3.0), 1.0);
}

void MAIN()
{
    vec2 uv = grid.x > 0.0 ? (floor(at * grid) + 0.5) / grid : at;
    vec2 p = vec2(uv.x * ratio, uv.y);
    vec4 color = scene == 0 ? aurora(p) : scene == 1 ? clouds(p) : scene == 2 ? stars(p - vec2(0.5 * ratio, 0.0))
        : scene == 3 ? rain(p) : scene == 4 ? falling(p, false) : scene == 5 ? falling(p, true) : scene == 6 ? waves(p)
        : scene == 7 ? fire(p) : plasma(p);
    if (grid.x > 0.0) {
        // Few colors, mixed in the pattern of old game consoles.
        vec2 cell = mod(floor(at * grid), 4.0), half_ = floor(cell / 2.0), low = mod(cell, 2.0);
        float order = (4.0 * mod(2.0 * low.x + 3.0 * low.y, 4.0) + mod(2.0 * half_.x + 3.0 * half_.y, 4.0)) / 16.0 + 0.03125;
        float alpha = step(order, color.w);
        vec3 plain = color.w > 0.0 ? color.xyz / color.w : vec3(0.0);
        color = vec4(floor(plain * 6.0 + order) / 6.0 * alpha, alpha);
    }
    FRAGCOLOR = color;
}
