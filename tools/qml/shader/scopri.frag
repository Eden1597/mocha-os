#version 440
// La foto del desktop di prima se ne va da sinistra a destra dietro un taglio obliquo e morbido: dove è passata
// la luce resta trasparente e si vede il desktop nuovo. Stesso taglio di mochavivo/contents/shader/luce.frag.
// Dopo una modifica: qsb-qt6 --qt6 -o scopri.frag.qsb scopri.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf { mat4 qt_Matrix; float qt_Opacity; float k; vec4 orlo; };
layout(binding = 1) uniform sampler2D source;
void main() {
    float d = mix(-0.12, 1.42, k) - (qt_TexCoord0.x + 0.28 * (1.0 - qt_TexCoord0.y));
    float a = smoothstep(0.0, 0.10, d);
    vec3 foto = texture(source, qt_TexCoord0).rgb * (1.0 - a);
    float luce = 0.35 * exp(-pow((d - 0.04) / 0.035, 2.0)) * smoothstep(-0.05, 0.02, d);
    fragColor = vec4(foto + orlo.rgb * luce, 1.0 - a) * qt_Opacity;
}
