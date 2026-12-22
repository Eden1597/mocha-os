// Nebulosa: gas luminoso e polveri scure, con stelle giovani
vec3 scena(vec2 uv, vec2 px){
  vec2 p = (px - .5*uRes)/uRes.y;
  vec2 w = vec2(fbm(p*2.2+uSeed), fbm(p*2.2+vec2(3.1,7.4)));
  float gas = fbm(p*1.6 + 1.6*w);
  float gas2 = fbm(p*3.1 - 1.2*w + 4.);
  float forma = exp(-dot(p*vec2(.75,1.25)-vec2(.12,-.05), p*vec2(.75,1.25)-vec2(.12,-.05))*4.5);
  float dens = smoothstep(.45,.9,gas)*forma;
  vec3 c = CRUST*.35;
  c += mix(MAUVE, ROSE, gas2)*dens*.8;
  c += SAPH*smoothstep(.55,.9,gas2)*forma*.55;
  c += PEACH*pow(dens,3.)*1.3;                                // regioni piu' calde
  // polveri scure che tagliano il gas
  float pol = smoothstep(.55,.75,fbm(p*4.+w*2.+9.));
  c *= 1. - .75*pol*forma;
  // stelle
  for(int k=0;k<3;k++){
    float sc = k==0 ? 60. : (k==1 ? 160. : 420.);
    vec2 gp = (p+.5)*sc; vec2 id = floor(gp); float hsh = hash12(id+float(k)*13.);
    float soglia = k==0 ? .985 : (k==1 ? .95 : .9);
    vec2 o = fract(gp)-hash22(id);
    float r = length(o);
    float st = step(soglia,hsh)*(smoothstep(.08,0.,r) + (k==0 ? .25*exp(-r*7.) + .5*smoothstep(.015,0.,abs(o.x))*smoothstep(.45,0.,abs(o.y)) + .5*smoothstep(.015,0.,abs(o.y))*smoothstep(.45,0.,abs(o.x)) : 0.));
    c += mix(LAV, PEACH, hash12(id+5.))*st*(k==0?1.6:(k==1?.8:.4));
  }
  float vig = smoothstep(1.3,.3,length((uv-.5)*vec2(1.2,1.)));
  return aces(c*1.0)*mix(.4,1.,vig);
}
