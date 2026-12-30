#version 440
// Il filo di luce sul bordo del vetro, dal lato della luna o del sole, e un velo tenue che entra di poco.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float raggio;
    float verso;      // 0 la luce e' dietro la finestra, 1 arriva da un lato
    float forza;
    vec2 misura;
    vec2 n;           // da che parte arriva la luce
    vec4 tinta;
};
void main() {
    vec2 m = misura * 0.5, p = qt_TexCoord0 * misura - m, q = abs(p) - m + raggio;
    float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - raggio;      // negativa dentro
    float dentro = clamp(0.5 - d, 0.0, 1.0);
    float lato = dot(p / m, n) / max(0.001, abs(n.x) + abs(n.y));           // 1 nell'angolo verso la luce
    float peso = mix(0.45, clamp(lato * 1.15 + 0.1, 0.0, 1.0), verso);
    float filo = clamp(d + 2.0, 0.0, 1.0) * 0.80, velo = exp(d / 26.0) * 0.11;
    float a = dentro * peso * forza * max(filo, velo) * tinta.a * qt_Opacity;
    fragColor = vec4(tinta.rgb * a, a);
}
