import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { useImgTex } from "./texload";
import { rand } from "../theme";

export const R = 100;

/** black space with soft baked stars */
export const SpaceEnv: React.FC<{ exposure?: number }> = ({ exposure = 1.0 }) => {
  const { gl, scene } = useThree();
  useLayoutEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = exposure;
    scene.environment = null;
    scene.fog = null;
    scene.background = new THREE.Color("#010207");
  }, [gl, scene, exposure]);
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 4096;
    c.height = 2048;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#010207";
    ctx.fillRect(0, 0, 4096, 2048);
    for (let i = 0; i < 3000; i++) {
      const x = rand(i) * 4096;
      const y = rand(i + 7777) * 2048;
      const b = rand(i + 333) ** 2;
      const r = 0.5 + b;
      const g = ctx.createRadialGradient(x, y, 0, x, y, r * 2);
      g.addColorStop(0, `rgba(235,240,255,${0.2 + b * 0.7})`);
      g.addColorStop(1, "rgba(235,240,255,0)");
      ctx.fillStyle = g;
      ctx.fillRect(x - r * 2, y - r * 2, r * 4, r * 4);
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }, []);
  return (
    <mesh>
      <sphereGeometry args={[5000, 48, 24]} />
      <meshBasicMaterial map={tex} side={THREE.BackSide} fog={false} toneMapped={false} />
    </mesh>
  );
};

export const latLon = (lat: number, lon: number, r: number) => {
  const phi = THREE.MathUtils.degToRad(lon + 180);
  const th = THREE.MathUtils.degToRad(90 - lat);
  return new THREE.Vector3(-Math.cos(phi) * Math.sin(th) * r, Math.cos(th) * r, Math.sin(phi) * Math.sin(th) * r);
};

const atmoMat = () =>
  new THREE.ShaderMaterial({
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    uniforms: { c: { value: new THREE.Color("#5f9dff") } },
    vertexShader: `varying vec3 vN; varying vec3 vP;
      void main(){ vN = normalize(normalMatrix*normal); vec4 mv = modelViewMatrix*vec4(position,1.0); vP = mv.xyz; gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `uniform vec3 c; varying vec3 vN; varying vec3 vP;
      void main(){ float f = 1.0 - abs(dot(normalize(-vP), vN)); f = pow(f, 2.8); gl_FragColor = vec4(c * f * 1.2, f); }`,
  });

/** Earth (no tilt, no spin: world coords == latLon) */
export const Earth: React.FC<{ dim?: number; children?: React.ReactNode }> = ({ dim = 1, children }) => {
  const day = useImgTex("tex/earth_atmos_2048.jpg", (t) => {
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 16;
  });
  const nrm = useImgTex("tex/earth_normal_2048.jpg", (t) => (t.anisotropy = 16));
  const spec = useImgTex("tex/earth_specular_2048.jpg");
  const clouds = useImgTex("tex/earth_clouds_1024.png", (t) => {
    t.colorSpace = THREE.SRGBColorSpace;
  });
  const atmo = useMemo(() => atmoMat(), []);
  return (
    <group>
      <mesh>
        <sphereGeometry args={[R, 160, 80]} />
        {day && nrm && spec && (
          <meshPhongMaterial
            map={day}
            color={new THREE.Color(dim, dim, dim)}
            normalMap={nrm}
            normalScale={new THREE.Vector2(0.8, -0.8)}
            specularMap={spec}
            specular={new THREE.Color("#3b4b5c")}
            shininess={16}
          />
        )}
      </mesh>
      <mesh rotation={[0, 0.4, 0]}>
        <sphereGeometry args={[R * 1.006, 96, 48]} />
        {clouds && <meshLambertMaterial map={clouds} transparent opacity={0.45 * dim} depthWrite={false} />}
      </mesh>
      {children}
      <mesh material={atmo}>
        <sphereGeometry args={[R * 1.03, 96, 48]} />
      </mesh>
    </group>
  );
};

/* ---- submarine cable routes (approximate sea paths between real landing regions; illustration) ---- */
type LL = [number, number];
export const ID_LAND: LL[] = [
  [-6.1, 106.8], // Jakarta
  [1.1, 104.0], // Batam
  [1.5, 124.8], // Manado
];
export const ROUTES: { pts: LL[]; id?: boolean }[] = [
  { pts: [[40.6, -73.5], [43, -50], [48, -25], [50.6, -6], [50.8, -4.5]] },
  { pts: [[36.8, -75.8], [38, -50], [42, -20], [43.5, -3]] },
  { pts: [[39.5, -74], [45, -45], [52, -20], [54, -10]] },
  { pts: [[-3.7, -38.5], [5, -32], [25, -22], [38.7, -9.4]] },
  { pts: [[43.3, 5.4], [38, 10], [34, 25], [31.3, 32.3], [27, 34.4], [20, 39], [12.6, 43.6], [12.2, 51], [16, 62], [19, 72.8]] },
  { pts: [[19, 72.8], [12, 73.5], [6.5, 79.8], [5.8, 88], [5.8, 95], [3, 100.5], [1.25, 103.8]] },
  { pts: [[25.2, 55.3], [24, 60], [21, 66], [19, 72.8]] },
  { pts: [[31.3, 32.3], [24, 37], [16, 41], [12.6, 43.6], [6, 50], [-4, 40]] },
  { pts: [[1.25, 103.8], [5, 107.5], [12, 111.5], [18, 113.5], [22.3, 114.2]] },
  { pts: [[22.3, 114.2], [24.5, 120.5], [28, 125], [32, 131], [35, 139.8]] },
  { pts: [[1.25, 103.8], [0.2, 105.2], [-3, 106.8], [-6.1, 106.8]], id: true },
  { pts: [[1.25, 103.8], [1.1, 104.0]], id: true },
  { pts: [[-6.1, 106.8], [-8.5, 107.5], [-14, 110], [-24, 111.5], [-31.9, 115.6]], id: true },
  { pts: [[-31.9, 115.6], [-36.5, 118], [-38.5, 130], [-39.5, 145], [-33.9, 151.3]] },
  { pts: [[1.25, 103.8], [-1.5, 108.5], [-4.5, 114], [-3, 119], [1.5, 124.8], [6, 131], [13.4, 144.8], [21, 170], [21.3, 202], [30, 225], [34, 241.6]], id: true },
  { pts: [[35, 139.8], [40, 155], [45, 180], [45, 210], [40, 230], [34, 241.6]] },
  { pts: [[35, 139.8], [44, 160], [50, 190], [48, 220], [45.6, 236]] },
  { pts: [[-33.9, 151.3], [-36.8, 174.8], [-20, 190], [0, 200], [21.3, 202], [30, 225], [34, 241.6]] },
  { pts: [[35, 139.8], [26, 128], [18, 123], [14.6, 120.9], [8, 123.5], [1.5, 124.8]], id: true },
  { pts: [[38.7, -9.4], [28, -15], [14.7, -17.6], [4, -8], [6.4, 3.4], [-5, 8], [-20, 10], [-33.9, 18.4]] },
  { pts: [[-33.9, 18.4], [-37, 25], [-31, 32], [-25, 36.5], [-15, 42], [-4, 40]] },
  { pts: [[25.8, -80.1], [19, -74], [11, -63], [0, -45], [-10, -34], [-22.9, -43.2]] },
  { pts: [[34, 241.6], [20, 252], [8, 270], [0, 278], [-12, 282.9]] },
  { pts: [[25.8, -80.1], [21, -86], [15, -82], [9.4, -79.9]] },
  { pts: [[13.1, 80.3], [8, 85], [5.8, 92], [5.8, 95]] },
];

const routeCurve = (pts: LL[], r: number) => {
  const out: THREE.Vector3[] = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = latLon(pts[i][0], pts[i][1], 1);
    const b = latLon(pts[i + 1][0], pts[i + 1][1], 1);
    const ang = a.angleTo(b);
    const n = Math.max(4, Math.ceil(ang / 0.02));
    for (let k = 0; k < n; k++) {
      const s = k / n;
      const v = new THREE.Vector3().copy(a).multiplyScalar(Math.sin((1 - s) * ang) / Math.sin(ang)).add(new THREE.Vector3().copy(b).multiplyScalar(Math.sin(s * ang) / Math.sin(ang)));
      out.push(v.normalize().multiplyScalar(r));
    }
  }
  const l = pts[pts.length - 1];
  out.push(latLon(l[0], l[1], r));
  return new THREE.CatmullRomCurve3(out, false, "centripetal");
};

/** glowing cable lines drawn on the sea, revealed by `progress` (staggered per route), with light pulses */
export const CableNet: React.FC<{ t: number; progress: number; idGlow?: number; pulses?: number; width?: number }> = ({ t, progress, idGlow = 0, pulses = 0, width = 1 }) => {
  const data = useMemo(
    () =>
      ROUTES.map((r) => {
        const c = routeCurve(r.pts, R * 1.0035);
        const seg = Math.max(40, Math.ceil(c.getLength() / 1.2));
        return { curve: c, geo: new THREE.TubeGeometry(c, seg, 0.22, 6, false), id: !!r.id, len: c.getLength() };
      }),
    [],
  );
  useLayoutEffect(() => {
    data.forEach((d, i) => {
      const local = Math.max(0, Math.min(1, progress * 1.6 - (i / data.length) * 0.6));
      const total = d.geo.index ? d.geo.index.count : 0;
      d.geo.setDrawRange(0, Math.floor((total * local) / 6) * 6);
    });
  });
  return (
    <group>
      {data.map((d, i) => {
        const hot = d.id ? idGlow : 0;
        const col = new THREE.Color("#4fd2ff").lerp(new THREE.Color("#ffc23a"), hot);
        return (
          <group key={i}>
            <mesh geometry={d.geo} scale={1}>
              <meshBasicMaterial color={col.clone().multiplyScalar(1.6 + hot)} toneMapped={false} transparent opacity={0.95} />
            </mesh>
            {pulses > 0 &&
              Array.from({ length: 3 }).map((_, k) => {
                const u = (t * (0.12 + rand(i * 7 + k) * 0.1) * (60 / Math.max(30, d.len)) * 3 + rand(i * 3 + k)) % 1;
                const p = d.curve.getPointAt(u);
                return (
                  <mesh key={k} position={p}>
                    <sphereGeometry args={[0.55 * width, 10, 8]} />
                    <meshBasicMaterial color={new THREE.Color("#e9fbff").multiplyScalar(3)} toneMapped={false} transparent opacity={pulses} />
                  </mesh>
                );
              })}
          </group>
        );
      })}
    </group>
  );
};

/** landing marker (pulsing ring) */
export const Landing: React.FC<{ ll: LL; t: number; k: number; color?: string }> = ({ ll, t, k, color = "#ffc23a" }) => {
  const p = latLon(ll[0], ll[1], R * 1.004);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), p.clone().normalize());
  const pulse = (t * 0.9) % 1;
  if (k <= 0) return null;
  return (
    <group position={p} quaternion={q} scale={k}>
      <mesh>
        <circleGeometry args={[0.9, 32]} />
        <meshBasicMaterial color={new THREE.Color(color).multiplyScalar(2)} toneMapped={false} />
      </mesh>
      <mesh>
        <ringGeometry args={[1.4 + pulse * 3, 1.8 + pulse * 3, 48]} />
        <meshBasicMaterial color={new THREE.Color(color).multiplyScalar(2)} transparent opacity={1 - pulse} toneMapped={false} depthWrite={false} />
      </mesh>
    </group>
  );
};

/** camera looking at the globe from above a lat/lon */
export const globeCam = (lat: number, lon: number, dist: number, fov = 34, lookLat?: number, lookLon?: number) => {
  const p = latLon(lat, lon, dist);
  const l = lookLat !== undefined && lookLon !== undefined ? latLon(lookLat, lookLon, R * 0.2) : new THREE.Vector3();
  return { pos: [p.x, p.y, p.z] as [number, number, number], look: [l.x, l.y, l.z] as [number, number, number], fov };
};
