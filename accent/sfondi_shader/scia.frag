// Scia: fasci di fili di luce che ondeggiano, come una foto a lunga esposizione
float curva(float x, float k){
  return .5 + .17*sin(x*1.3 + k*.045 + uSeed) + .07*sin(x*2.9 - k*.03 + 1.3) + .04*sin(x*5.1 + k*.11);
}
vec3 scena(vec2 uv, vec2 px){
  float asp = uRes.x/uRes.y; float x = uv.x*asp;
  vec3 c = mix(CRUST*.6, BASE*.7, uv.y);
  c += MAUVE*.06*exp(-length(uv-vec2(.3,.6))*2.5);
  float pxs = 1./uRes.y;
  vec3 luce = vec3(0.);
  for(int k=0;k<56;k++){
    float kk = float(k);
    float y = curva(x, kk) + (kk-28.)*.0016*(1.+.8*sin(x*1.1+kk*.07));
    float dy = (curva(x+.001,kk)-curva(x-.001,kk))/.002;
    float d = abs(uv.y - y)/sqrt(1.+dy*dy);
    float w = pxs*(1.2 + 1.4*hash12(vec2(kk,3.)));
    float core = exp(-d*d/(w*w));
    float alone = exp(-d/(pxs*45.))*.022;
    float lungo = smoothstep(-.1,.25,uv.x)*smoothstep(1.1,.7,uv.x);        // il fascio sfuma ai lati
    vec3 col = mix(mix(SAPH, MAUVE, smoothstep(.0,.5,uv.x)), mix(PINK,PEACH,.6), smoothstep(.45,1.,uv.x));
    col = mix(col, LAV, hash12(vec2(kk,9.))*.4);
    luce += col*(core*.55 + alone)*lungo;
  }
  c += luce;
  float vig = smoothstep(1.3,.3,length((uv-.5)*vec2(1.2,1.)));
  return aces(c*1.2)*mix(.5,1.,vig);
}
