#version 300 es
// Mocha OS: vetro appannato. Sfoca leggermente la finestra, la rende lattiginosa e meno satura.
// "frost" va da 0 (finestra nitida) a 1 (appannata). Le texture sono a alfa premoltiplicato.
precision highp float;
uniform sampler2D sampler;
uniform vec4 modulation;
uniform float saturation;
uniform float frost;
in vec2 texcoord0;
out vec4 fragColor;

void main()
{
    vec4 base = texture(sampler, texcoord0);
    vec2 px = 1.0 / vec2(textureSize(sampler, 0));
    vec4 c = base;
    if (frost > 0.001) {
        float r = 4.5 * frost;
        vec4 sum = base * 0.16;
        // due anelli di campioni (8 + 8): una sfocatura morbida e poco costosa
        for (int i = 0; i < 8; i++) {
            float a = float(i) * 0.785398 + 0.39;
            vec2 d = vec2(cos(a), sin(a)) * px;
            sum += texture(sampler, texcoord0 + d * r) * 0.065;
            sum += texture(sampler, texcoord0 + d * r * 2.2) * 0.04;
        }
        c = mix(base, sum, clamp(frost * 1.4, 0.0, 1.0));
        float g = dot(c.rgb, vec3(0.2126, 0.7152, 0.0722));
        c.rgb = mix(c.rgb, vec3(g), 0.30 * frost);                        // meno saturo
        c.rgb = mix(c.rgb, vec3(0.80, 0.84, 0.96) * c.a, 0.10 * frost);   // velo lattiginoso
    }
    if (saturation != 1.0) {
        float g2 = dot(c.rgb, vec3(0.2126, 0.7152, 0.0722));
        c.rgb = mix(vec3(g2), c.rgb, saturation);
    }
    fragColor = c * modulation;
}
