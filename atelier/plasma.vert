VARYING vec3 localNormal;
VARYING vec3 worldNormal;

void MAIN()
{
    localNormal = NORMAL;
    worldNormal = NORMAL_MATRIX * NORMAL;
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
