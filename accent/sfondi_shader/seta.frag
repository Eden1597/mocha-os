// Seta: un drappo di raso che si piega, illuminato da una luce radente
float hgt(vec2 p){
  vec2 q = vec2(noise(p*.35 + uSeed), noise(p*.35 + vec2(5.2,1.3)));
  float w = p.x*1.1 - p.y*.75 + 2.4*q.x;
  float a = sin(w*3.6 + 2.2*q.y);
  float b = sin((p.x*.4 + p.y*1.3 + 1.6*q.y)*2.4);
  return .5 + .34*a + .16*b;
}
vec3 scena(vec2 uv, vec2 px){
  vec2 p = (px - .5*uRes)/uRes.y * 2.4;
  float e = 1.5/uRes.y;
  float h = hgt(p);
  vec2 g = vec2(hgt(p+vec2(e,0.))-hgt(p-vec2(e,0.)), hgt(p+vec2(0.,e))-hgt(p-vec2(0.,e)))/(2.*e);
  vec3 n = normalize(vec3(-g*.30, 1.));
  vec3 L = normalize(vec3(-.55,.65,.55)), V = vec3(0,0,1), Hh = normalize(L+V);
  float dif = max(dot(n,L),0.);
  float spe = pow(max(dot(n,Hh),0.), 70.);
  float sheen = pow(1.-n.z, 1.6);
  vec3 alb = mix(BASE*.55, mix(MAUVE, PINK, smoothstep(.4,.9,h)), smoothstep(.15,.85,h));
  vec3 c = alb*(.02 + .75*pow(dif,3.));
  c += spe*mix(PINK, vec3(1.), .3)*.7;
  c += sheen*mix(PEACH, ROSE, uv.x)*.35*dif;
  c += BLUE*.05*(1.-dif);                       // riflesso freddo nelle ombre
  float vig = smoothstep(1.25, .2, length((uv-.5)*vec2(1.25,1.)));
  return aces(c*.8)*mix(.3,1.,vig);
}
