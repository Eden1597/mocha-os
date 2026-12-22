// Marmo: inchiostri che si mescolano, con venature di luce
vec3 scena(vec2 uv, vec2 px){
  vec2 p = (px - .5*uRes)/uRes.y * .65;
  vec2 q = vec2(fbm(p + uSeed), fbm(p + vec2(5.2,1.3)));
  vec2 r = vec2(fbm(p + 3.8*q + vec2(1.7,9.2)), fbm(p + 3.8*q + vec2(8.3,2.8)));
  float f = fbm(p + 3.6*r);
  vec3 c = mix(CRUST*.2, BASE*.6, clamp(f*1.4,0.,1.));
  c = mix(c, MAUVE*.55, smoothstep(.5,1.2,dot(r,r))*.8);
  c = mix(c, SAPH*.45, clamp(q.y*q.y*1.4,0.,1.)*.45);
  c = mix(c, PINK*.8, smoothstep(.62,.95,f)*.7);
  // venature dorate: linee sottili dove il campo attraversa certi livelli
  float v = abs(fract(f*7. + r.x*2.)-.5);
  float vena = smoothstep(.035,.0,v) * smoothstep(.35,.75,length(r));
  c += PEACH*1.4*vena;
  c += PEACH*.25*smoothstep(.12,.0,v)*smoothstep(.35,.75,length(r));
  // rilievo leggero, come vernice lucida
  float e = 2./uRes.y;
  float fx = fbm(p+vec2(e,0.) + 3.6*r) - f;

  float vig = smoothstep(1.35,.25,length((uv-.5)*vec2(1.2,1.)));
  return aces(c*1.1)*mix(.4,1.,vig);
}
