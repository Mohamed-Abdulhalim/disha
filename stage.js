import * as T from './vendor/three.module.min.js';

const OUT = 6.2, H = 7.2, CURTAIN_Z = 2;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const mix = (a, b, t) => a + (b - a) * t;
const ease = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const track = (keys, p) => {
  let i = 0;
  while (i < keys.length - 2 && p > keys[i + 1][0]) i++;
  const [a, x] = keys[i], [b, y] = keys[i + 1];
  return mix(x, y, ease(a, b, p));
};

function canvasTexture(w, h, paint) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  paint(c.getContext('2d'), w, h);
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

function sweep(path, profile, segments, closed = true) {
  const n = profile(0).length, pos = [], idx = [], uv = [];
  for (let i = 0; i <= segments; i++) {
    const t = i / segments, { p, n: nn } = path(t), ring = profile(t);
    ring.forEach(([a, b], j) => { pos.push(p.x + nn.x * a, p.y + nn.y * a, p.z + b); uv.push(t * 8, j / n); });
  }
  for (let i = 0; i < segments; i++) for (let j = 0; j < n; j++) {
    const a = i * n + j, b = i * n + (j + 1) % n, c = a + n, d = b + n;
    idx.push(a, c, b, b, c, d);
  }
  if (closed) for (const [r, flip] of [[0, 0], [segments, 1]]) {
    const { p } = path(r / segments), k = pos.length / 3;
    pos.push(p.x, p.y, p.z); uv.push(0, 0);
    for (let j = 0; j < n; j++) { const a = r * n + j, b = r * n + (j + 1) % n; flip ? idx.push(k, b, a) : idx.push(k, a, b); }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

const superellipse = (w, h, e = 4, n = 28) => Array.from({ length: n }, (_, i) => {
  const a = i / n * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
  return [Math.sign(c) * Math.abs(c) ** (2 / e) * w, Math.sign(s) * Math.abs(s) ** (2 / e) * h];
});

const lathe = (pts, seg = 72) => new T.LatheGeometry(new T.SplineCurve(pts.map(q => new T.Vector2(...q))).getPoints(48).map(v => (v.x = Math.max(0, v.x), v)).reverse(), seg);

function leatherBump() {
  return canvasTexture(256, 256, (x, w, h) => {
    x.fillStyle = '#808080'; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 5200; i++) {
      const v = 90 + Math.random() * 90 | 0;
      x.strokeStyle = `rgba(${v},${v},${v},.5)`;
      x.beginPath();
      x.arc(Math.random() * w, Math.random() * h, 1 + Math.random() * 3, Math.random() * 6, Math.random() * 6 + 2);
      x.stroke();
    }
  });
}

function buildHeadset(mats) {
  const g = new T.Group();
  const add = (geo, mat, parent = g) => { const m = new T.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; parent.add(m); return m; };
  const arc = (rx, ry, y0, from, to) => t => {
    const a = mix(from, to, t) * Math.PI / 180;
    const n = new T.Vector3(Math.cos(a) / rx, Math.sin(a) / ry, 0).normalize();
    return { p: new T.Vector3(Math.cos(a) * rx, y0 + Math.sin(a) * ry, 0), n };
  };
  const cap = (t, k) => Math.sqrt(clamp(1 - Math.max(0, Math.abs(t - .5) * 2 - (1 - k)) ** 2 / (k * k), .0004));

  add(sweep(arc(1.02, 1.12, .28, 6, 174), t => { const c = cap(t, .06); return superellipse(.034 * mix(.6, 1, c), mix(.15, .12, Math.abs(t - .5) * 2) * c, 5); }, 120), mats.shell);
  add(sweep(arc(.945, 1.045, .28, 34, 146), t => { const c = cap(t, .16); return superellipse(.062 * c, .128 * c, 2.6); }, 110), mats.leather);

  for (const s of [-1, 1]) {
    const rod = add(new T.CylinderGeometry(.03, .03, .42, 20), mats.steel);
    rod.position.set(s * 1.035, .32, 0);
    const sleeve = add(new T.CylinderGeometry(.052, .046, .14, 24), mats.dark);
    sleeve.position.set(s * 1.03, .43, 0);

    const yoke = add(new T.TorusGeometry(.485, .026, 14, 72, Math.PI), mats.steel);
    yoke.rotation.y = Math.PI / 2; yoke.scale.y = 1.12; yoke.position.set(s * 1.05, -.37, 0);
    for (const z of [-1, 1]) {
      const pin = add(new T.SphereGeometry(.05, 20, 16), mats.steel);
      pin.position.set(s * 1.05, -.37, z * .475);
    }

    const cup = new T.Group();
    cup.position.set(s * 1.03, -.37, 0);
    cup.rotation.z = -s * Math.PI / 2;
    cup.scale.set(1.17, 1, 1);
    g.add(cup);
    add(lathe([[0, .17], [.2, .17], [.31, .155], [.39, .1], [.425, .02], [.42, -.06], [.39, -.1], [0, -.1]]), mats.shell, cup);
    const plate = add(new T.CylinderGeometry(.262, .262, .03, 72), mats.dark, cup);
    plate.position.y = .168;
    const ring = add(new T.TorusGeometry(.268, .013, 14, 90), mats.glow, cup);
    ring.rotation.x = Math.PI / 2; ring.position.y = .181; ring.castShadow = false;
    const badge = add(lathe([[0, .012], [.08, .012], [.105, .006], [.11, -.01], [0, -.01]]), mats.steel, cup);
    badge.position.y = .19;
    const pad = add(new T.TorusGeometry(.285, .115, 26, 80), mats.leather, cup);
    pad.rotation.x = Math.PI / 2; pad.position.y = -.17; pad.scale.z = 1.05;
    const mesh = add(new T.CylinderGeometry(.22, .22, .04, 48), mats.dark, cup);
    mesh.position.y = -.14;
  }

  const joint = add(new T.CylinderGeometry(.075, .085, .1, 32), mats.dark);
  joint.rotation.z = Math.PI / 2; joint.position.set(-1.23, -.62, .13);
  const boom = new T.CatmullRomCurve3([[-1.25, -.62, .13], [-1.24, -.76, .34], [-1.12, -.9, .66], [-.88, -.96, .9], [-.6, -.96, 1]].map(v => new T.Vector3(...v)));
  add(new T.TubeGeometry(boom, 70, .021, 12), mats.steel);
  const foam = add(new T.CapsuleGeometry(.078, .14, 10, 28), mats.foam);
  foam.rotation.set(0, .28, Math.PI / 2); foam.position.set(-.5, -.96, 1.02);
  const collar = add(new T.CylinderGeometry(.04, .034, .07, 20), mats.dark);
  collar.rotation.set(0, .28, Math.PI / 2); collar.position.set(-.635, -.96, .985);
  return g;
}

const FOLD = `
uniform float uOpen,uLag,uSide,uTime,uSwing;
varying float vFold;
varying float vHigh;
vec3 fN;vec3 fP;
void drape(vec3 q){
  float v=q.y/${H.toFixed(1)};
  float o=mix(uLag,uOpen,smoothstep(0.,1.,v));
  float w=${OUT.toFixed(1)}-o;
  float u=uSide<0.?q.x:1.-q.x;
  float amp=(.085+.032*o)*mix(1.25,.72,v);
  float ph=u*78.+.9*sin(u*7.+uSide)+.3*sin(v*3.+u*5.);
  float f=sin(ph)+.32*sin(2.3*ph+1.);
  float d=78.+6.3*cos(u*7.+uSide)+1.5*cos(v*3.+u*5.);
  float dz=amp*(cos(ph)+.736*cos(2.3*ph+1.))*d;
  float low=(1.-v)*(1.-v);
  float x=uSide*(${OUT.toFixed(1)}-w*u)+uSwing*low*uSide*.5;
  float z=amp*f+low*.05*sin(uTime*.55+u*8.)+uSwing*low*.35;
  fP=vec3(x,q.y,z);
  fN=normalize(vec3(dz/(uSide*w),0.,1.));
  vFold=f/1.32;vHigh=v;
}`;

function curtainMaterial(side, color, rich) {
  const m = rich
    ? new T.MeshPhysicalMaterial({ color, roughness: .92, sheen: 1, sheenColor: new T.Color('#a04a5c'), sheenRoughness: .38, side: T.DoubleSide })
    : new T.MeshStandardMaterial({ color, roughness: .85, side: T.DoubleSide });
  m.envMapIntensity = .35;
  const u = m.userData.u = { uOpen: { value: 0 }, uLag: { value: 0 }, uSide: { value: side }, uTime: { value: 0 }, uSwing: { value: 0 } };
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\n' + FOLD)
      .replace('#include <beginnormal_vertex>', 'drape(position);vec3 objectNormal=fN;')
      .replace('#include <begin_vertex>', 'vec3 transformed=fP;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vFold;varying float vHigh;')
      .replace('#include <color_fragment>', '#include <color_fragment>\nfloat fo=gl_FrontFacing?vFold:-vFold;diffuseColor.rgb*=mix(.16,1.1,smoothstep(-1.,.75,fo))*mix(.55,1.,smoothstep(0.,.22,vHigh));');
  };
  return m;
}

function pairOfCurtains(z, color, rich) {
  const geo = new T.PlaneGeometry(1, H, 420, 14);
  geo.translate(.5, H / 2, 0);
  const g = new T.Group();
  g.position.z = z;
  const mats = [-1, 1].map(s => {
    const m = new T.Mesh(geo, curtainMaterial(s, color, rich));
    m.frustumCulled = false;
    g.add(m);
    return m.material.userData.u;
  });
  return { g, mats };
}

export function mount(canvas, { lite = false, lang = 'en' } = {}) {
  const r = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  r.toneMapping = T.NeutralToneMapping;
  r.toneMappingExposure = 1.08;
  r.shadowMap.enabled = true;
  r.shadowMap.type = T.PCFSoftShadowMap;

  const scene = new T.Scene();
  scene.background = new T.Color('#14050a');
  scene.fog = new T.Fog('#14050a', 13, 30);
  const cam = new T.PerspectiveCamera(30, 1, .1, 60);

  const room = new T.Scene();
  const panel = (c, i, x, y, z, w, h) => {
    const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(i), side: T.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m);
  };
  room.background = new T.Color('#12060a');
  panel('#ffe9d6', 9, 0, 6, 1, 4, 3);
  panel('#ffe2c8', 5, -6, 2.5, 4, 1.4, 5);
  panel('#bdd7ea', 6, 6, 1.5, -3, 1.2, 6);
  panel('#ffe2c8', 3, 5, 3, 5, 2.5, 2.5);
  panel('#bdd7ea', 3, -5, 1, -5, 1, 5);
  panel('#7a1d32', 1.2, 0, 1, -7, 9, 5);
  const pm = new T.PMREMGenerator(r);
  scene.environment = pm.fromScene(room, .025).texture;
  pm.dispose();

  const bump = leatherBump();
  bump.wrapS = bump.wrapT = T.RepeatWrapping;
  const mats = {
    shell: new T.MeshPhysicalMaterial({ color: '#efe6e1', roughness: .42, clearcoat: .55, clearcoatRoughness: .22 }),
    leather: new T.MeshPhysicalMaterial({ color: '#5d1022', roughness: .5, bumpMap: bump, bumpScale: 1.1, clearcoat: .18, clearcoatRoughness: .5 }),
    steel: new T.MeshStandardMaterial({ color: '#c9bfbc', roughness: .24, metalness: 1 }),
    dark: new T.MeshPhysicalMaterial({ color: '#1f0a10', roughness: .38, metalness: .4, clearcoat: .4 }),
    foam: new T.MeshStandardMaterial({ color: '#a9cbe3', roughness: 1, bumpMap: bump, bumpScale: 2 }),
    glow: new T.MeshStandardMaterial({ color: '#bdd7ea', roughness: .3, emissive: '#9fcdf0', emissiveIntensity: .3 })
  };

  const set = new T.Group();
  scene.add(set);
  const headset = buildHeadset(mats);
  headset.position.y = 1.52;
  set.add(headset);
  const solid = (geo, mat, y, parent = set) => { const m = new T.Mesh(geo, mat); m.position.y = y; m.castShadow = m.receiveShadow = true; parent.add(m); return m; };
  solid(new T.CylinderGeometry(.034, .034, 2.5, 32), mats.steel, 1.48);
  solid(lathe([[0, .055], [.3, .055], [.44, .04], [.47, 0], [.46, -.03], [0, -.03]]), mats.dark, .2);
  solid(new T.CylinderGeometry(.075, .1, .07, 32), mats.steel, .28);
  const saddle = sweep(t => { const a = mix(62, 118, t) * Math.PI / 180; return { p: new T.Vector3(Math.cos(a) * .885, 1.79 + Math.sin(a) * .955, 0), n: new T.Vector3(Math.cos(a), Math.sin(a), 0) }; }, () => superellipse(.028, .1, 5), 40);
  solid(saddle, mats.steel, 0);

  const lacquer = new T.MeshPhysicalMaterial({ color: '#2a0911', roughness: .32, clearcoat: .7, clearcoatRoughness: .16 });
  solid(new T.CylinderGeometry(1.42, 1.46, .16, 110), lacquer, .08, scene);
  const trim = solid(new T.TorusGeometry(1.43, .012, 10, 140), mats.steel, .155, scene);
  trim.rotation.x = Math.PI / 2;

  const planks = canvasTexture(1024, 1024, (x, w, h) => {
    for (let i = 0; i < 16; i++) {
      const y = i * h / 16, k = 34 + Math.random() * 16;
      x.fillStyle = `rgb(${k + 14 | 0},${k * .5 | 0},${k * .5 | 0})`;
      x.fillRect(0, y, w, h / 16);
      for (let j = 0; j < 46; j++) {
        x.strokeStyle = `rgba(${Math.random() > .5 ? '120,60,55' : '8,2,3'},${Math.random() * .16})`;
        const yy = y + Math.random() * h / 16;
        x.beginPath(); x.moveTo(0, yy); x.bezierCurveTo(w * .3, yy + Math.random() * 5 - 2, w * .7, yy + Math.random() * 5 - 2, w, yy); x.stroke();
      }
      x.fillStyle = '#080203'; x.fillRect(0, y, w, 2.5);
      x.fillRect((i * 397) % w, y, 2.5, h / 16);
    }
  });
  planks.wrapS = planks.wrapT = T.RepeatWrapping;
  planks.repeat.set(3, 3); planks.rotation = Math.PI / 2;
  const floor = new T.Mesh(new T.PlaneGeometry(24, 24), new T.MeshStandardMaterial({ map: planks, roughness: .46, envMapIntensity: .5 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true;
  scene.add(floor);

  const front = pairOfCurtains(CURTAIN_Z, '#5f1628', !lite);
  const back = pairOfCurtains(-9.6, '#451422', false);
  scene.add(front.g, back.g);

  const key = new T.SpotLight('#ffe6cf', 0, 18, .25, .55, 1.6);
  key.position.set(0, 7.6, .4);
  key.castShadow = true;
  key.shadow.mapSize.set(lite ? 1024 : 2048, lite ? 1024 : 2048);
  key.shadow.bias = -.0004; key.shadow.normalBias = .02; key.shadow.radius = 5;
  key.shadow.camera.near = 3; key.shadow.camera.far = 10;
  const fill = new T.SpotLight('#ffdcc4', 0, 30, .5, 1, 1.4);
  fill.position.set(-2.5, 4.4, 11); fill.target.position.set(0, 2, 0);
  const rim = new T.SpotLight('#a9d2f2', 0, 16, .27, .7, 1.4);
  rim.position.set(3.8, 4.2, -4.4); rim.target.position.set(0, 1.5, 0);
  const work = new T.SpotLight('#ffd9b8', 0, 20, .8, 1, 1.4);
  work.position.set(-3.4, 4.6, -5.4); work.target.position.set(0, 1.5, 1.2);
  scene.add(key, key.target, fill, fill.target, rim, rim.target, work, work.target);

  const beam = new T.Mesh(
    new T.CylinderGeometry(.12, 1, 1, 96, 1, true).translate(0, -.5, 0).rotateX(-Math.PI / 2),
    new T.ShaderMaterial({
      transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending,
      uniforms: { k: { value: 0 }, t: { value: 0 } },
      vertexShader: 'varying vec3 n,v;varying float d;varying vec3 w;void main(){vec4 q=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=normalize(-q.xyz);d=position.z;w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*q;}',
      fragmentShader: 'uniform float k,t;varying vec3 n,v;varying float d;varying vec3 w;void main(){float e=pow(abs(dot(normalize(n),normalize(v))),2.2);float s=.86+.14*sin(w.y*2.1+w.x*3.+t*.35)*sin(w.z*2.7-t*.22);gl_FragColor=vec4(vec3(1.,.86,.74)*e*s*mix(.42,.045,smoothstep(0.,1.,d))*k,1.);}'
    }));
  scene.add(beam);

  const N = lite ? 160 : 420, dp = new Float32Array(N * 3), ds = new Float32Array(N);
  for (let i = 0; i < N; i++) { dp.set([(Math.random() - .5) * 5, Math.random() * 5.5, (Math.random() - .5) * 5], i * 3); ds[i] = Math.random(); }
  const dg = new T.BufferGeometry();
  dg.setAttribute('position', new T.BufferAttribute(dp, 3));
  dg.setAttribute('s', new T.BufferAttribute(ds, 1));
  const dust = new T.Points(dg, new T.ShaderMaterial({
    transparent: true, depthWrite: false, blending: T.AdditiveBlending,
    uniforms: { k: { value: 0 }, t: { value: 0 }, a: { value: key.position }, g: { value: new T.Vector3(0, -1, 0) }, px: { value: 1 } },
    vertexShader: 'attribute float s;uniform float t,k,px;uniform vec3 a,g;varying float o;void main(){vec3 q=position;q.x+=.35*sin(t*.13+s*40.);q.y=mod(q.y+t*.035*(.4+s)+3.,5.5);q.z+=.35*cos(t*.11+s*70.);vec3 r=q-a;float l=dot(r,g);float off=length(r-g*l)/max(l*.245,.01);o=k*(1.-smoothstep(.55,1.05,off))*(.35+.65*s)*(.6+.4*sin(t*.8+s*90.));vec4 m=modelViewMatrix*vec4(q,1.);gl_PointSize=px*(.012+.022*s*s)/-m.z;gl_Position=projectionMatrix*m;}',
    fragmentShader: 'varying float o;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(1.,.88,.76)*smoothstep(.5,.05,d)*o,1.);}'
  }));
  dust.frustumCulled = false;
  scene.add(dust);

  const cp = [], cs = [];
  for (let row = 0; row < 13; row++) {
    const n = 20 + row * 3;
    for (let i = 0; i < n; i++) {
      if (Math.random() < .22) continue;
      cp.push(((i + (row % 2) * .5) / (n - 1) - .5) * (9 + row * 1.5) + (Math.random() - .5) * .42, .1 + row * .31 + Math.random() * .17, 6.5 + row * 1.05);
      cs.push(Math.random());
    }
  }
  const cg = new T.BufferGeometry();
  cg.setAttribute('position', new T.Float32BufferAttribute(cp, 3));
  cg.setAttribute('s', new T.Float32BufferAttribute(cs, 1));
  const crowd = new T.Points(cg, new T.ShaderMaterial({
    transparent: true, depthWrite: false, blending: T.AdditiveBlending,
    uniforms: { k: { value: 0 }, t: { value: 0 }, px: { value: 1 } },
    vertexShader: 'attribute float s;uniform float k,t,px;varying float o;varying float c;void main(){float on=smoothstep(s*.7,s*.7+.3,k);o=on*(.45+.55*fract(s*7.))*(.82+.18*sin(t*(.6+s)+s*60.));c=step(.62,fract(s*13.));vec4 m=modelViewMatrix*vec4(position,1.);gl_PointSize=px*(.075+.075*fract(s*29.))/-m.z;gl_Position=projectionMatrix*m;}',
    fragmentShader: 'varying float o;varying float c;void main(){float d=length(gl_PointCoord-.5)*2.;float a=smoothstep(1.,.8,d)*(.55+.45*smoothstep(.4,1.,d));gl_FragColor=vec4(mix(vec3(1.,.72,.5),vec3(.62,.82,1.),c)*a*o*.8,1.);}'
  }));
  crowd.frustumCulled = false;
  scene.add(crowd);

  const glowTex = canvasTexture(256, 256, (x, w) => {
    const g = x.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,250,244,1)'); g.addColorStop(.07, 'rgba(255,238,220,.95)'); g.addColorStop(.2, 'rgba(255,205,170,.32)'); g.addColorStop(.5, 'rgba(255,170,140,.07)'); g.addColorStop(1, 'rgba(255,160,130,0)');
    x.fillStyle = g; x.fillRect(0, 0, w, w);
  });
  const lamps = [[-2.7, 4.6, 9.5, 2.4], [-.95, 4.95, 10, 1.9], [.95, 4.95, 10, 1.9], [2.7, 4.6, 9.5, 2.4]].map(([x, y, z, s]) => {
    const p = new T.Sprite(new T.SpriteMaterial({ map: glowTex, blending: T.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0, fog: false }));
    p.position.set(x, y, z); p.userData.s = s; scene.add(p); return p;
  });

  const marks = [0, 1, 2].map(() => {
    const m = new T.Mesh(new T.PlaneGeometry(2, 2), new T.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, fog: false, toneMapped: false }));
    m.rotation.set(-Math.PI / 2, 0, Math.PI);
    m.renderOrder = 2;
    scene.add(m);
    return m;
  });
  let words = lang, tall = false;
  const label = async l => {
    words = l;
    const names = l === 'ar' ? ['شهر', '٣ شهور', '٦ شهور'] : ['1 month', '3 months', '6 months'];
    try { await document.fonts.load('700 60px Alexandria', names.join('')); } catch {}
    if (words !== l) return;
    marks.forEach((m, i) => {
      m.material.map?.dispose();
      m.material.map = canvasTexture(512, 512, x => {
        const g = x.createRadialGradient(256, 256, 20, 256, 256, 250);
        g.addColorStop(0, '#fff3e6'); g.addColorStop(.72, '#f4d9c2'); g.addColorStop(.9, 'rgba(236,190,160,.55)'); g.addColorStop(1, 'rgba(236,180,150,0)');
        x.fillStyle = g; x.fillRect(0, 0, 512, 512);
        x.fillStyle = '#2b0a13'; x.textAlign = 'center'; x.textBaseline = 'middle';
        x.direction = l === 'ar' ? 'rtl' : 'ltr';
        x.font = `700 ${tall ? 84 : 74}px Alexandria, sans-serif`;
        x.fillText(names[i], 256, 258);
      });
      m.material.needsUpdate = true;
    });
  };
  const ready = label(lang);

  const knots = [0, .25, .5, .74, 1, 2, 3];
  const pathOf = tall => new T.CatmullRomCurve3((tall
    ? [[0, 1.95, 10.6], [.2, 1.7, 5], [1.1, 1.6, 2.2], [3.2, 1.5, -.5], [2, 1.6, -6.2], [-.6, 1.3, -6.6], [0, 8.6, -8.6]]
    : [[0, 1.95, 9.8], [.3, 1.7, 4.6], [1.3, 1.5, 2.1], [3.1, 1.4, -.6], [2.2, 1.5, -6], [-1, 1.2, -6.5], [0, 6.3, -8.3]]
  ).map(v => new T.Vector3(...v)), false, 'centripetal');
  let path = pathOf(false), W = 1, Hh = 1, open = 0, lag = 0, vel = 0, lagV = 0;
  const pos = new T.Vector3(), tar = new T.Vector3(), dir = new T.Vector3(), mouse = new T.Vector2(), soft = new T.Vector2();

  return {
    ready, renderer: r,
    compile: () => r.compileAsync ? r.compileAsync(scene, cam) : Promise.resolve(r.compile(scene, cam)),
    label,
    aim(x, y) { mouse.set(x, y); },
    quality(level) {
      r.setPixelRatio(level > 1 ? 1 : Math.min(devicePixelRatio, level ? 1.25 : 1.8));
      if (level > 1) { dg.setDrawRange(0, 120); key.shadow.autoUpdate = false; key.shadow.needsUpdate = true; }
      if (level > 2) r.setPixelRatio(.75);
    },
    size(w, h) {
      W = w; Hh = h;
      r.setSize(w, h, false);
      const a = w / h;
      if (tall !== a < .85) { tall = !tall; label(words); }
      path = pathOf(tall);
      cam.aspect = a;
      cam.fov = tall ? 42 : a < 1.25 ? 36 : 30;
      const px = h * r.getPixelRatio() / Math.tan(cam.fov * Math.PI / 360) * .5;
      dust.material.uniforms.px.value = crowd.material.uniforms.px.value = px * 2;
    },
    draw(p, dt, time, reveal, rtl) {
      let i = 0;
      while (i < knots.length - 2 && p > knots[i + 1]) i++;
      path.getPoint((i + clamp((p - knots[i]) / (knots[i + 1] - knots[i]))) / (knots.length - 1), pos);
      soft.lerp(mouse, 1 - Math.exp(-dt * 3.5));
      const heroish = 1 - ease(0, .4, p), backside = p > .7 ? -1 : 1;
      cam.position.copy(pos);
      cam.position.x += soft.x * .22 * backside;
      cam.position.y += soft.y * -.1;
      tar.set(0, track([[0, 1.4], [.5, 1.4], [1, 1.35], [2, 1.75], [3, .7]], p), track([[0, 0], [2, .6], [3, -.6]], p));
      cam.lookAt(tar);
      const side = ease(.45, 1, p) * (tall ? 0 : .17) * (rtl ? 1 : -1) * (1 + ease(2.2, 3, p) * .2);
      const lift = tall ? track([[0, -.045], [.5, .02], [1, .15], [3, .15]], p) : track([[0, -.2], [.5, 0], [3, .02]], p);
      cam.setViewOffset(W, Hh, side * W, lift * Hh, W, Hh);

      const reach = Math.tan(cam.fov * Math.PI / 360) * cam.aspect * (tall ? 8.6 : 7.8);
      const wide = Math.min(2.75, reach * (tall ? .8 : .66));
      const goal = track([[0, wide], [.3, Math.max(wide, 2.7)], [.52, Math.max(wide, 2.7)], [.9, .02], [1.35, .02], [1.9, 4.3], [3, 4.3]], p) * reveal;
      const steps = Math.max(1, Math.ceil(dt / .02));
      for (let s = 0; s < steps; s++) {
        const h = dt / steps;
        open += (goal - open) * (1 - Math.exp(-h * 7));
        lagV += ((open - lag) * 26 - lagV * 6.2) * h;
        lag += lagV * h;
      }
      vel += (clamp((open - lag) * .5, -.6, .6) - vel) * (1 - Math.exp(-dt * 6));
      for (const u of front.mats) { u.uOpen.value = open; u.uLag.value = clamp(lag, 0, 5); u.uTime.value = time; u.uSwing.value = vel; }
      for (const u of back.mats) u.uTime.value = time;

      const lit = ease(.25, .9, reveal);
      const k = track([[0, 1], [.35, 1], [.85, .1], [1.4, .1], [1.75, 1.15], [2.3, 1.1], [2.75, .4], [3, .4]], p) * lit;
      key.intensity = 330 * k;
      fill.intensity = track([[0, 46], [.4, 26], [.9, 0], [1.5, 0], [1.9, 74], [2.6, 20], [3, 14]], p) * mix(.55, 1, lit);
      rim.intensity = track([[0, 95], [.6, 60], [1, 14], [1.6, 14], [2, 46], [3, 26]], p) * lit;
      work.intensity = track([[0, 0], [.4, 6], [.95, 92], [1.35, 92], [1.7, 14], [2.4, 18], [3, 40]], p);
      scene.environmentIntensity = track([[0, .42], [1, .3], [1.6, .2], [2, .34], [3, .4]], p) * mix(.3, 1, lit);
      mats.glow.emissiveIntensity = track([[0, .5], [.8, .05], [1.55, .05], [1.85, 5], [3, 4]], p);

      key.target.position.set(soft.x * .75 * heroish, .8, -soft.y * .3 * heroish);
      key.target.updateMatrixWorld();
      dir.copy(key.target.position).sub(key.position).normalize();
      beam.position.copy(key.position);
      beam.scale.set(1.86, 1.86, 7.5);
      beam.lookAt(tar.copy(key.position).add(dir));
      beam.material.uniforms.k.value = k;
      beam.material.uniforms.t.value = time;
      dust.material.uniforms.k.value = k * 1.1 + track([[0, 0], [1, .12], [2, 0], [3, 0]], p);
      dust.material.uniforms.t.value = time;
      dust.material.uniforms.g.value.copy(dir);

      crowd.material.uniforms.k.value = ease(1.3, 1.95, p) * (1 - ease(2.35, 2.8, p));
      crowd.material.uniforms.t.value = time;
      lamps.forEach((l, n) => {
        const on = ease(1.45 + n * .1, 1.6 + n * .1, p) * (1 - ease(2.25, 2.7, p));
        l.material.opacity = on; l.scale.setScalar(l.userData.s * mix(.6, 1, on));
        l.visible = on > .002;
      });

      const span = tall ? Math.min(1.08, cam.aspect * 2) : 1.5;
      marks.forEach((m, n) => {
        const on = ease(2.45 + n * .16, 2.62 + n * .16, p), c = (1 - n) * (rtl ? -1 : 1);
        m.position.set(c * span, .012, tall ? -2.35 : -2.15 + Math.abs(c) * .55);
        m.scale.setScalar((tall ? .56 : .76) * mix(.75, 1, on));
        m.material.opacity = on; m.visible = on > .002 && !!m.material.map;
      });

      set.rotation.y = track([[0, -.42], [.6, -.1], [1, .35], [2, -.25], [3, .25]], p) + soft.x * .16 + Math.sin(time * .3) * .05;
      r.render(scene, cam);
    }
  };
}
