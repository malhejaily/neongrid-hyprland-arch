#version 300 es
precision highp float;
in vec2 v_texcoord;
uniform sampler2D tex;
out vec4 fragColor;
void main() {
    vec4 pixel = texture(tex, v_texcoord);
    fragColor = vec4(pixel.rgb * vec3(1.0, 0.87, 0.69), pixel.a);
}
