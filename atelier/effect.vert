VARYING vec3 place;
VARYING vec3 spot;
VARYING vec3 slope;

// Shared by the four effects. The pattern follows the object when it moves, turns or grows.
void MAIN()
{
    vec4 world = MODEL_MATRIX * vec4(VERTEX, 1.0);
    spot = world.xyz;
    place = (anchor * world).xyz * ratio / 50.0;
    slope = NORMAL_MATRIX * NORMAL;
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
