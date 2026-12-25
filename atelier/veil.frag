VARYING vec2 at;

// Share of the picture kept at this distance from a side. Without a length, the side stays sharp.
float keep(float inside, float length)
{
    return length > 0.0 ? smoothstep(0.0, 1.0, inside / length) : 1.0;
}

void MAIN()
{
    vec2 place = vec2(at.x, 1.0 - at.y), pixel = 0.5 / extent;
    vec4 found = vec4(0.0);
    if (blur > 0.0) {
        float sum = 0.0;
        for (int i = 0; i < 40; ++i) {
            // Points spread evenly over a disc, heavier near its center.
            float far = sqrt((float(i) + 0.5) / 40.0), turn = float(i) * 2.39996, weight = exp(-2.0 * far * far);
            vec2 near = place + far * blur * vec2(cos(turn), sin(turn)) / extent;
            found += weight * texture(picture, clamp(near, pixel, 1.0 - pixel));
            sum += weight;
        }
        found /= sum;
    } else {
        found = texture(picture, place);
    }
    vec2 spot = place * extent;
    // The picture is already multiplied by its opacity.
    FRAGCOLOR = found * keep(spot.x - bounds.x, ends.x) * keep(spot.y - bounds.y, ends.y)
                      * keep(bounds.z - spot.x, ends.z) * keep(bounds.w - spot.y, ends.w);
}
