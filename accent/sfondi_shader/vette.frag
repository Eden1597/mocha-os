// Vette: catene di montagne di notte, nebbia nelle valli, luna e stelle
float ridged(vec2 p){ float a=.5, s=0.; for(int i=0;i<5;i++){ float n = 1.-abs(noise(p)*2.-1.); s += a*n*n; p = p*2.03+11.3; a*=.5; } return s; }
vec3 scena(vec2 uv, vec2 px){
  float asp = uRes.x/uRes.y; float x = uv.x*asp;
  // cielo
  vec3 c = mix(LAV*.30, BASE*.55, smoothstep(.35,.75,uv.y));
  c = mix(c, CRUST*.5, smoothstep(.7,1.,uv.y));
  vec2 mp = vec2(.30*asp, .76);
  float r = length(vec2(x,uv.y)-mp);
  c += LAV*1.4*smoothstep(.034,.031,r);                                // luna
  c -= LAV*.25*smoothstep(.034,.0,r)*fbm(vec2(x,uv.y)*90.);           // mari lunari
  c += LAV*.35*exp(-r*9.) + BLUE*.12*exp(-r*3.);
  // stelle di varie grandezze
  for(int k=0;k<2;k++){
    float sc = k==0 ? 140. : 380.;
    vec2 gp = vec2(x,uv.y)*sc; vec2 id = floor(gp); float hsh = hash12(id+float(k)*7.);
    float sz = k==0 ? .09 : .05;
    float st = smoothstep(sz,0.,length(fract(gp)-hash22(id))) * step(k==0?.975:.93, hsh);
    c += mix(LAV, PEACH, hash12(id+1.))*st*(k==0?1.4:.6)*smoothstep(.45,.8,uv.y);
  }
  // via lattea appena accennata
  float band = exp(-pow((uv.y - .62 - .25*(uv.x-.5)),2.)*60.);
  c += MAUVE*.10*band*fbm(vec2(x,uv.y)*6.) ;
  // montagne: dal fondo al primo piano
  const int N = 6;
  for(int k=0;k<N;k++){
    float i = float(k);
    float d = i/float(N-1);
    float y = .47 - i*.06 + .26*(1.-d*.45)*(ridged(vec2(x*(.55+i*.18) + i*31.7, i*5.1))-.40);
    if(uv.y < y){
      float sotto = y-uv.y;
      vec3 roccia = mix(LAV*.30, CRUST*.12, pow(d,.7));
      // creste toccate dalla luna (che sta a sinistra)
      float e = .0015;
      float sl = (ridged(vec2((x+e)*(.55+i*.18)+i*31.7, i*5.1)) - ridged(vec2((x-e)*(.55+i*.18)+i*31.7, i*5.1)));
      roccia += LAV*.35*exp(-sotto*180.)*(1.-d*.6)*smoothstep(.0,-.02,sl);
      roccia *= .7+.3*exp(-sotto*10.);
      c = roccia;
    }
    // nebbia che sale dalla valle dietro ogni catena
    float fogY = .50 - i*.065 - .02;
    float nebbia = exp(-max(uv.y-fogY+.06,0.)*28.)*smoothstep(fogY-.2, fogY, uv.y);
    c = mix(c, LAV*.45, nebbia*.35*(1.-d*.7)*fbm(vec2(x*1.5+i, uv.y*4.)));
  }
  float vig = smoothstep(1.3,.3,length((uv-.5)*vec2(1.2,1.)));
  return aces(c*1.25)*mix(.6,1.,vig);
}
