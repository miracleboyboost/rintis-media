import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Water } from "three/examples/jsm/objects/Water.js";
import { Sky } from "three/examples/jsm/objects/Sky.js";
import { rnd, tex } from "./core";

/* tileable water normal map from integer-frequency waves (no external image) */
let _wn: THREE.DataTexture | null = null;
export const waterNormals = () => {
  if (_wn) return _wn;
  const N = 512;
  const data = new Uint8Array(N * N * 4);
  const waves = Array.from({ length: 28 }, (_, i) => ({
    kx: Math.round((rnd(i + 1) - 0.5) * 22) || 1,
    ky: Math.round((rnd(i + 41) - 0.5) * 22) || 2,
    a: 0.6 / (1 + i * 0.3),
    p: rnd(i + 81) * Math.PI * 2,
  }));
  for (let y = 0; y < N; y++)
    for (let x = 0; x < N; x++) {
      let dx = 0, dy = 0;
      for (const q of waves) {
        const c = Math.cos((2 * Math.PI * (q.kx * x + q.ky * y)) / N + q.p) * q.a;
        dx += c * q.kx * 0.05;
        dy += c * q.ky * 0.05;
      }
      const l = Math.hypot(dx, dy, 1);
      const i = (y * N + x) * 4;
      data[i] = ((-dx / l) * 0.5 + 0.5) * 255;
      data[i + 1] = ((-dy / l) * 0.5 + 0.5) * 255;
      data[i + 2] = ((1 / l) * 0.5 + 0.5) * 255;
      data[i + 3] = 255;
    }
  _wn = new THREE.DataTexture(data, N, N);
  _wn.wrapS = _wn.wrapT = THREE.RepeatWrapping;
  _wn.needsUpdate = true;
  return _wn;
};

export type SeaProps = {
  t: number;
  sun: THREE.Vector3;
  waterColor?: string;
  /** sun glint strength (three default 2.0 is a white blowout; keep low) */
  glint?: number;
  shiny?: number;
  size?: number;
  distortion?: number;
  turbidity?: number;
  rayleigh?: number;
  mie?: number;
  shallow?: { file: string; rect: [number, number, number, number]; color?: string };
  sky?: boolean;
  water?: boolean;
  sunColor?: string;
  sunIntensity?: number;
  ambient?: number;
  ambientSky?: string;
  ambientGround?: string;
  envIntensity?: number;
  shadow?: { size: number; center: [number, number, number]; res?: number };
  /** multiply the sky (darken / tint) */
  skyTint?: [number, number, number];
  speed?: number;
  clouds?: number;
  /** replace the physical sky with a dim gradient dome [horizon, zenith] (ash-overcast sky) */
  dome?: [string, string];
};

const domeMat = (h: string, z: string) =>
  new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: { ch: { value: new THREE.Color(h) }, cz: { value: new THREE.Color(z) } },
    vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: `uniform vec3 ch; uniform vec3 cz; varying vec3 vD;
      void main(){ float k = smoothstep(-0.05, 0.6, vD.y); gl_FragColor = vec4(mix(ch, cz, k), 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }`,
  });

export const SkySea: React.FC<SeaProps> = ({
  t,
  sun,
  waterColor = "#0a3644",
  glint = 0.35,
  shiny = 160,
  size = 7.0,
  distortion = 2.2,
  turbidity = 2.5,
  rayleigh = 1.0,
  mie = 0.004,
  shallow,
  sky: showSky = true,
  water: showWater = true,
  sunColor = "#fff1dc",
  sunIntensity = 3.0,
  ambient = 0.4,
  ambientSky = "#b8d4ec",
  ambientGround = "#2d3a33",
  envIntensity = 0.35,
  shadow,
  skyTint,
  speed = 1,
  clouds = 0,
  dome,
}) => {
  const { gl, scene } = useThree();
  const domeMesh = useMemo(() => (dome ? new THREE.Mesh(new THREE.SphereGeometry(40000, 32, 16), domeMat(dome[0], dome[1])) : null), []);
  const sky = useMemo(() => {
    const s = new Sky();
    s.scale.setScalar(50000);
    const m = s.material as THREE.ShaderMaterial;
    const tint = skyTint ?? [1, 1, 1];
    // soft knee on the sky's HDR values: thin smoke in front of a very bright sky otherwise blends to saturated blue
    m.fragmentShader = m.fragmentShader.replace(
      "gl_FragColor = vec4( retColor, 1.0 );",
      `vec3 rc = retColor * vec3(${tint.map((v) => v.toFixed(3)).join(",")}); rc = rc * 1.25 / (1.0 + 0.3 * rc); gl_FragColor = vec4( rc, 1.0 );`,
    );
    return s;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const water = useMemo(() => {
    const w = new Water(new THREE.PlaneGeometry(120000, 120000), {
      textureWidth: 1024,
      textureHeight: 1024,
      waterNormals: waterNormals(),
      sunDirection: new THREE.Vector3(),
      sunColor: new THREE.Color(sunColor).getHex(),
      waterColor: new THREE.Color(waterColor).getHex(),
      distortionScale: distortion,
      fog: false,
    });
    w.rotation.x = -Math.PI / 2;
    // objects flagged userData.noReflect are hidden from the mirror pass (rough sea: no crisp object reflections)
    const ob = w.onBeforeRender.bind(w);
    w.onBeforeRender = (r, sc, c, g, mt, gr) => {
      const hid: THREE.Object3D[] = [];
      sc.traverse((o) => {
        if (o.userData.noReflect && o.visible) {
          o.visible = false;
          hid.push(o);
        }
      });
      ob(r, sc, c, g, mt, gr);
      for (const o of hid) o.visible = true;
    };
    const m = w.material as THREE.ShaderMaterial;
    m.uniforms.glint = { value: glint };
    m.uniforms.shiny = { value: shiny };
    m.uniforms.shallowMap = { value: shallow ? tex(shallow.file, false) : null };
    m.uniforms.shallowRect = { value: new THREE.Vector4(...(shallow?.rect ?? [0, 0, 1, 1])) };
    m.uniforms.shallowColor = { value: new THREE.Color(shallow?.color ?? "#2a8c8a") };
    m.uniforms.useShallow = { value: shallow ? 1 : 0 };
    m.fragmentShader = m.fragmentShader
      .replace("uniform vec3 waterColor;", "uniform vec3 waterColor; uniform float glint; uniform float shiny; uniform sampler2D shallowMap; uniform vec4 shallowRect; uniform vec3 shallowColor; uniform float useShallow;")
      .replace("sunLight( surfaceNormal, eyeDirection, 100.0, 2.0, 0.5, diffuseLight, specularLight );", "sunLight( surfaceNormal, eyeDirection, shiny, glint, 0.5, diffuseLight, specularLight );")
      .replace(
        "vec3 scatter = max( 0.0, dot( surfaceNormal, eyeDirection ) ) * waterColor;",
        `vec2 suv = (worldPosition.xz - shallowRect.xy) / shallowRect.zw;
         float sh = 0.0;
         if (useShallow > 0.5 && suv.x > 0.0 && suv.x < 1.0 && suv.y > 0.0 && suv.y < 1.0) sh = texture2D(shallowMap, suv).r;
         vec3 wc = mix(waterColor, shallowColor, sh * 0.85);
         vec3 scatter = max( 0.0, dot( surfaceNormal, eyeDirection ) ) * wc;`,
      );
    return w;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  // environment map from the sky (PBR reflections on objects)
  const env = useMemo(() => {
    const pm = new THREE.PMREMGenerator(gl);
    const sc = new THREE.Scene();
    const s2 = new Sky();
    s2.scale.setScalar(1000);
    const u = s2.material.uniforms;
    u.turbidity.value = turbidity;
    u.rayleigh.value = rayleigh;
    u.mieCoefficient.value = mie;
    u.mieDirectionalG.value = 0.8;
    u.sunPosition.value.copy(sun);
    if (u.cloudCoverage) u.cloudCoverage.value = 0;
    if (u.showSunDisc) u.showSunDisc.value = false;
    if (dome) sc.add(new THREE.Mesh(new THREE.SphereGeometry(500, 32, 16), domeMat(dome[0], dome[1])));
    else sc.add(s2);
    const rt = pm.fromScene(sc, 0.04);
    pm.dispose();
    return rt.texture;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gl]);
  useLayoutEffect(() => {
    scene.fog = null;
    scene.background = null;
    scene.environment = env;
    scene.environmentIntensity = envIntensity;
    const u = sky.material.uniforms;
    u.turbidity.value = turbidity;
    u.rayleigh.value = rayleigh;
    u.mieCoefficient.value = mie;
    u.mieDirectionalG.value = 0.8;
    u.sunPosition.value.copy(sun);
    if (u.cloudCoverage) { u.cloudCoverage.value = clouds; u.cloudDensity.value = 0.25; }
    if (u.showSunDisc) u.showSunDisc.value = false;
    const wu = (water.material as THREE.ShaderMaterial).uniforms;
    wu.time.value = t * 0.55 * speed;
    wu.size.value = size;
    wu.sunDirection.value.copy(sun).normalize();
  });
  const lp = sun.clone().multiplyScalar(4000);
  if (shadow) lp.add(new THREE.Vector3(...shadow.center));
  return (
    <>
      {showSky ? (domeMesh ? <primitive object={domeMesh} /> : <primitive object={sky} />) : null}
      {showWater ? <primitive object={water} /> : null}
      <directionalLight
        position={lp.toArray()}
        intensity={sunIntensity}
        color={sunColor}
        castShadow={!!shadow}
        shadow-mapSize-width={shadow?.res ?? 2048}
        shadow-mapSize-height={shadow?.res ?? 2048}
        shadow-camera-left={-(shadow?.size ?? 100)}
        shadow-camera-right={shadow?.size ?? 100}
        shadow-camera-top={shadow?.size ?? 100}
        shadow-camera-bottom={-(shadow?.size ?? 100)}
        shadow-camera-near={10}
        shadow-camera-far={9000}
        shadow-bias={-0.0004}
        shadow-normalBias={0.6}
      >
        {shadow ? <object3D attach="target" position={shadow.center} /> : null}
      </directionalLight>
      <hemisphereLight args={[ambientSky, ambientGround, ambient]} />
    </>
  );
};
