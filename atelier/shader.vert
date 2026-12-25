VARYING vec2 at;

// The rectangle fills its picture, wherever the camera is.
void MAIN()
{
    at = VERTEX.xy / 100.0 + 0.5;
    POSITION = vec4(VERTEX.xy / 50.0, 0.0, 1.0);
}
