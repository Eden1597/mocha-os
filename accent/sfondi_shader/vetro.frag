// Vetro: forme lucide sospese nel buio, con riflessi iridescenti
float smin(float a, float b, float k){ float h = clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,-s,s,c); }
float sdTorus(vec3 p, vec2 t){ vec2 q = vec2(length(p.xz)-t.x, p.y); return length(q)-t.y; }
float mappa(vec3 p){
  vec3 q = p - vec3(.9,.1,0.); q.yz *= rot(1.1); q.xy *= rot(.5);
  float d = sdTorus(q, vec2(.85,.30));
  d = smin(d, length(p-vec3(-.9,.35,.3))-.62, .45);
  d = smin(d, length(p-vec3(-.25,-.55,-.2))-.38, .40);
  d = min(d, length(p-vec3(2.35,.95,-.6))-.22);
  d = min(d, length(p-vec3(-2.3,-.8,-.4))-.30);
  return d;
}
vec3 normale(vec3 p){ vec2 e = vec2(.0007,0.);
  return normalize(vec3(mappa(p+e.xyy)-mappa(p-e.xyy), mappa(p+e.yxy)-mappa(p-e.yxy), mappa(p+e.yyx)-mappa(p-e.yyx))); }
vec3 ambiente(vec3 r){
  vec3 c = mix(CRUST*.4, BASE*.8, .5+.5*r.y);
  c += PINK*2.2*pow(max(dot(r, normalize(vec3(-.7,.6,.5))),0.), 24.);   // finestra di luce rosa
  c += SAPH*1.6*pow(max(dot(r, normalize(vec3(.8,.2,.4))),0.), 18.);    // luce azzurra
  c += PEACH*.6*pow(max(dot(r, normalize(vec3(0.,-1.,.2))),0.), 6.);    // rimbalzo caldo dal basso
  return c;
}
vec3 scena(vec2 uv, vec2 px){
  vec2 p = (px - .5*uRes)/uRes.y;
  vec3 ro = vec3(0.,0.,5.2), rd = normalize(vec3(p*1.25, -1.9));
  // sfondo: buio con due bagliori morbidi
  vec3 bg = BASE*.35 + MAUVE*.18*exp(-length(p-vec2(-.5,.3))*2.2) + SAPH*.10*exp(-length(p-vec2(.6,-.3))*2.6);
  float t = 0.; bool hit = false;
  for(int i=0;i<160;i++){ float d = mappa(ro+rd*t); if(d<.0004){hit=true;break;} t += d; if(t>12.) break; }
  if(!hit) return aces(bg);
  vec3 pos = ro+rd*t, n = normale(pos);
  float fr = pow(1.-max(dot(n,-rd),0.), 3.);
  vec3 rf = reflect(rd,n);
  float film = dot(n,-rd)*2.4 + pos.y*.6;
  vec3 iri = .5+.5*cos(6.2831*(film + vec3(0.,.33,.67)));
  vec3 c = mix(CRUST*.3, MAUVE*.12, .5+.5*n.y);                     // corpo scuro traslucido
  c += ambiente(rf)*(.06 + 1.1*fr)*mix(vec3(1.), iri*1.5, .6);
  c += pow(max(dot(rf, normalize(vec3(-.7,.6,.5))),0.),220.)*vec3(3.);
  // trasmissione: un po' di luce che passa dietro
  vec3 tr = refract(rd, n, .7);
  c += ambiente(tr)*.10*(1.-fr);
  float ao = clamp(mappa(pos+n*.15)/.15, 0., 1.);
  c *= .5+.5*ao;
  return aces(c*1.2);
}
