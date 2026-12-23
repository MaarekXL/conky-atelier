VARYING vec3 localNormal;
VARYING vec3 worldNormal;

// Turbulent bands on the surface of the energy core.
void MAIN()
{
    vec3 n = normalize(localNormal);
    vec3 p = n * 4.0;
    for (int i = 0; i < 4; ++i) {
        p += 0.53 * sin(p.zxy * 1.8 + rotationTime + float(i));
        p = p.yzx * 1.19;
    }
    float veins = pow(1.0 - abs(sin(p.y + p.x + 0.45*p.z)), 3.0);
    float facing = abs(normalize(worldNormal).z);
    float rim = pow(1.0-facing, 2.2);
    float heat = 0.14 + 0.45*facing*facing + 0.20*power + 0.57*veins;
    vec3 rgb = mix(vec3(0.94, 0.16, 0.025), vec3(1.0, 0.94, 0.63), heat);
    FRAGCOLOR = vec4(rgb + rim*vec3(0.7,0.82,0.71), 1.0);
}
