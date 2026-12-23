#version 440
// Lo sfondo nuovo entra da sinistra a destra dietro un taglio obliquo e morbido, con un filo di luce sul bordo:
// lo stesso passaggio del video di presentazione. «ritaglio» (x, y, larghezza, altezza da 0 a 1) è la parte
// dell'immagine che si vede quando le sue proporzioni non sono quelle dello schermo.
// Dopo una modifica: qsb-qt6 --qt6 -o luce.frag.qsb luce.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf { mat4 qt_Matrix; float qt_Opacity; float k; vec4 orlo; vec4 ritaglio; };
layout(binding = 1) uniform sampler2D source;
void main() {
    float p = qt_TexCoord0.x + 0.28 * (1.0 - qt_TexCoord0.y);
    float d = mix(-0.12, 1.42, k) - p;
    float a = smoothstep(0.0, 0.10, d);
    vec2 uv = clamp(qt_TexCoord0 + vec2(0.025 * (1.0 - a), 0.0), 0.0, 1.0);
    vec4 t = texture(source, ritaglio.xy + uv * ritaglio.zw);
    t.rgb += orlo.rgb * 0.35 * exp(-pow((d - 0.04) / 0.035, 2.0));
    fragColor = vec4(t.rgb, 1.0) * a * qt_Opacity;
}
