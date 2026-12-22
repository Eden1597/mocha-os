// Dune: deserto al crepuscolo, strati di sabbia che sfumano nella foschia
float cresta(float x, float i){
  float s = i*13.7 + uSeed;
  float y = .0;
  y += .060*sin(x*2.1 + s) + .035*sin(x*4.3 + s*1.7);
  y += .045*(fbm(vec2(x*1.3, s))-.5);
  // profilo da duna: lato al vento lungo, lato sottovento ripido
  y += .03*pow(.5+.5*sin(x*1.6+s*2.3), 4.);
  return y;
}
vec3 cielo(vec2 uv){
  float t = uv.y;
  vec3 c = mix(PEACH*1.2, ROSE*.9, smoothstep(.40,.55,t));
  c = mix(c, MAUVE*.40, smoothstep(.50,.70,t));
  c = mix(c, BASE*.9, smoothstep(.68,1.,t));
  vec2 sp = vec2(.62,.47);
  vec2 d = (uv-sp)*vec2(uRes.x/uRes.y,1.);
  float r = length(d);
  c += PEACH*1.6*smoothstep(.040,.036,r);                // sole
  c += PEACH*.55*exp(-r*7.) + ROSE*.25*exp(-r*2.5);       // alone
  // stelle appena accese in alto
  vec2 gp = uv*vec2(uRes.x/uRes.y,1.)*180.;
  vec2 id = floor(gp); float hsh = hash12(id+3.);
  float st = smoothstep(.06,.0,length(fract(gp)-hash22(id))) * step(.985,hsh) * smoothstep(.62,.95,uv.y);
  c += vec3(st)*.9;
  return c;
}
vec3 scena(vec2 uv, vec2 px){
  float asp = uRes.x/uRes.y;
  float x = uv.x*asp;
  vec3 c = cielo(uv);
  const int N = 7;
  for(int k=0;k<N;k++){
    float i = float(k);
    float base = .44 - i*.062;
    float y = base + cresta(x, i)*(1.+i*.35);
    if(uv.y < y){
      float depth = i/float(N-1);                          // 0 lontano .. 1 vicino
      float below = (y-uv.y);
      // luce del sole che arriva da destra: lato illuminato e lato in ombra
      float e = .03;
      float slope = (cresta(x+e,i)-cresta(x-e,i))/(2.*e);
      float lit = smoothstep(-.6,.6,-slope);
      vec3 lumi = mix(PEACH, ROSE*.6, depth*.7)*(1.-depth*.45);
      vec3 ombra = mix(MAUVE*.35, CRUST*.25, depth);
      vec3 sab = mix(ombra, lumi, lit*(1.-depth*.55));
      sab *= .35 + .65*exp(-below*9.);                     // piu' scuro scendendo
      sab += PEACH*.9*exp(-below*260.)*(1.-depth*.4);       // filo di luce sulla cresta
      // increspature del vento sugli strati vicini
      float rip = sin((x*90. + uv.y*400. + 6.*fbm(vec2(x*3.,uv.y*8.)))) ;

      vec3 haze = mix(PEACH*.9, ROSE*.7, .5);
      c = mix(sab, haze, (1.-depth)*.55*exp(-below*6.));
    }
  }
  float vig = smoothstep(1.3,.3,length((uv-.5)*vec2(1.2,1.)));
  return aces(c*1.05)*mix(.55,1.,vig);
}
