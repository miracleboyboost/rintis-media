import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { canvasTex, fbm } from "./texload";
import { rand } from "../theme";

/* ------------------------------------------------------------------
   Realistic shallow seabed (≈ 20–40 m deep, near shore):
   rippled sand with moving caustics, blue-green water fog, light shafts,
   marine snow, scattered rocks, an armoured cable lying on the sand.
   1 unit = 1 m.
------------------------------------------------------------------- */

export const WATER = { top: "#2a8296", mid: "#0f4a58", deep: "#05202a" };

/** seabed height (m) */
export const seabedH = (x: number, z: number) =>
  0.03 * Math.sin(x * 5.2 + 0.9 * Math.sin(z * 0.8)) * (0.6 + 0.4 * Math.sin(z * 0.37 + x * 0.05)) +
  0.012 * Math.sin(x * 11.3 + z * 2.1) +
  0.35 * Math.sin(x * 0.09 + 1.3) * Math.cos(z * 0.11) +
  0.18 * Math.sin(z * 0.23 + x * 0.04);

/** seabed without small ripples: a real cable rests across ripple crests */
export const seabedLow = (x: number, z: number) => 0.35 * Math.sin(x * 0.09 + 1.3) * Math.cos(z * 0.11) + 0.18 * Math.sin(z * 0.23 + x * 0.04) + 0.018;

export const SeabedEnv: React.FC<{ fog?: number; exposure?: number; palette?: { top: string; mid: string; deep: string } }> = ({ fog = 0.075, exposure = 1.05, palette = WATER }) => {
  const { gl, scene } = useThree();
  useLayoutEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = exposure;
    scene.fog = new THREE.FogExp2(palette.mid, fog);
    scene.background = new THREE.Color(palette.mid);
    scene.environment = null;
  }, [gl, scene, fog, exposure, palette]);
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        fog: false,
        uniforms: { top: { value: new THREE.Color(palette.top) }, mid: { value: new THREE.Color(palette.mid) }, deep: { value: new THREE.Color(palette.deep) } },
        vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
        fragmentShader: `uniform vec3 top; uniform vec3 mid; uniform vec3 deep; varying vec3 vD;
          void main(){ float y = vD.y; vec3 c = y > 0.0 ? mix(mid, top, smoothstep(0.0, 0.9, y)) : mix(mid, deep, smoothstep(0.0, -0.5, y));
          gl_FragColor = vec4(c, 1.0); }`,
      }),
    [palette],
  );
  return (
    <>
      <mesh material={mat} renderOrder={-1}>
        <sphereGeometry args={[400, 32, 16]} />
      </mesh>
      <hemisphereLight args={["#8fdcec", "#20302c", 1.1]} />
      <directionalLight position={[6, 30, 4]} intensity={1.6} color="#bdf0ff" />
    </>
  );
};

/* tileable caustic pattern baked once into a texture (cheap on software GL):
   bright net of light from wrapped Voronoi cell borders (F2 - F1) */
const causticTex = () =>
  canvasTex(
    "caustic",
    512,
    512,
    (ctx, w, h) => {
      const N = 7;
      const pts: [number, number][] = [];
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) pts.push([(i + 0.15 + rand(i * 31 + j * 7 + 1) * 0.7) / N, (j + 0.15 + rand(i * 13 + j * 29 + 5) * 0.7) / N]);
      const img = ctx.createImageData(w, h);
      for (let y = 0; y < h; y++)
        for (let x = 0; x < w; x++) {
          const u = x / w, v = y / h;
          let f1 = 9, f2 = 9;
          for (const [px, py] of pts)
            for (let oy = -1; oy <= 1; oy++)
              for (let ox = -1; ox <= 1; ox++) {
                const d = Math.hypot(u - px - ox, v - py - oy);
                if (d < f1) { f2 = f1; f1 = d; } else if (d < f2) f2 = d;
              }
          const e = (f2 - f1) * N;
          const c = Math.pow(Math.max(0, 1 - e / 0.32), 2.2);
          const k = Math.round(255 * c);
          const i4 = (y * w + x) * 4;
          img.data[i4] = img.data[i4 + 1] = img.data[i4 + 2] = k;
          img.data[i4 + 3] = 255;
        }
      ctx.putImageData(img, 0, 0);
    },
    false,
  );

/** MeshStandardMaterial + animated caustics (world xz): two drifting layers of a baked pattern */
export const causticMat = (params: THREE.MeshStandardMaterialParameters, strength: number) => {
  const m = new THREE.MeshStandardMaterial(params);
  const uni = { uTime: { value: 0 }, uCaus: { value: strength }, uCausTex: { value: causticTex() } };
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uni.uTime;
    sh.uniforms.uCaus = uni.uCaus;
    sh.uniforms.uCausTex = uni.uCausTex;
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWP;").replace("#include <fog_vertex>", "#include <fog_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;");
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", `#include <common>\nvarying vec3 vWP;\nuniform float uTime;\nuniform float uCaus;\nuniform sampler2D uCausTex;`)
      .replace(
        "#include <opaque_fragment>",
        `vec2 cp = vWP.xz * 0.36;
         vec2 wob = vec2(sin(vWP.z * 1.7 + uTime * 0.6), cos(vWP.x * 1.3 - uTime * 0.5)) * 0.035;
         float ca = texture2D(uCausTex, cp + wob + vec2(uTime * 0.031, uTime * 0.017)).r;
         float cb = texture2D(uCausTex, mat2(0.8, -0.6, 0.6, 0.8) * cp * 1.47 - wob + vec2(-uTime * 0.023, uTime * 0.027) + 0.37).r;
         float cz = (min(ca, cb) * 1.2 + ca * cb * 0.5 + (ca + cb) * 0.08) * 0.85;
         float up = clamp(normal.y * 0.5 + 0.5, 0.0, 1.0);
         outgoingLight += diffuseColor.rgb * vec3(0.75, 1.0, 1.0) * cz * uCaus * up;
         #include <opaque_fragment>`,
      );
  };
  m.customProgramCacheKey = () => "causticV2";
  m.userData.uni = uni;
  return m;
};

export const sandTex = () =>
  canvasTex("sand", 1024, 1024, (ctx, w, h) => {
    const img = ctx.createImageData(w, h);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        const n = fbm(x / 60, y / 60, 4);
        const g = rand(x * 1.37 + y * 913.1);
        const k = (n - 0.5) * 34 + (g - 0.5) * 38 + (g > 0.985 ? -60 : 0) + (g < 0.01 ? 40 : 0);
        img.data[i] = 170 + k;
        img.data[i + 1] = 160 + k;
        img.data[i + 2] = 132 + k * 0.9;
        img.data[i + 3] = 255;
      }
    ctx.putImageData(img, 0, 0);
  });

export const Sand: React.FC<{ t: number; cx?: number; cz?: number; size?: number; seg?: number; caus?: number; color?: string }> = ({ t, cx = 0, cz = 0, size = 90, seg = 420, caus = 1.0, color = "#cfc6a8" }) => {
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(size, size, seg, seg);
    g.rotateX(-Math.PI / 2);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i) + cx;
      const z = p.getZ(i) + cz;
      p.setY(i, seabedH(x, z));
    }
    g.computeVertexNormals();
    return g;
  }, [cx, cz, size, seg]);
  const mat = useMemo(() => {
    const tx = sandTex().clone();
    tx.needsUpdate = true;
    tx.repeat.set(size / 3, size / 3);
    return causticMat({ map: tx, color, roughness: 1, metalness: 0 }, caus);
  }, [size, caus, color]);
  useLayoutEffect(() => {
    mat.userData.uni.uTime.value = t;
  });
  return <mesh geometry={geo} material={mat} position={[cx, 0, cz]} receiveShadow />;
};

/** scattered half-buried rocks */
export const Rocks: React.FC<{ t: number; seed?: number; n?: number; area?: [number, number, number, number]; avoidZ?: [number, number] }> = ({ t, seed = 1, n = 40, area = [-30, 30, -30, 10], avoidZ }) => {
  const geo = useMemo(() => {
    const g = new THREE.IcosahedronGeometry(1, 3);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const v = new THREE.Vector3().fromBufferAttribute(p, i);
      const k = 1 + (fbm(v.x * 1.6 + 5, v.y * 1.6 + v.z * 1.3, 3) - 0.5) * 0.7;
      v.multiplyScalar(k);
      p.setXYZ(i, v.x, v.y * 0.62, v.z);
    }
    g.computeVertexNormals();
    return g;
  }, []);
  const mat = useMemo(() => causticMat({ color: "#5d6457", roughness: 0.95 }, 0.7), []);
  useLayoutEffect(() => {
    mat.userData.uni.uTime.value = t;
  });
  const list = useMemo(() => {
    const out: { p: [number, number, number]; s: number; r: number }[] = [];
    for (let i = 0; out.length < n && i < n * 6; i++) {
      const x = area[0] + rand(i * 3 + seed) * (area[1] - area[0]);
      const z = area[2] + rand(i * 7 + seed * 5) * (area[3] - area[2]);
      if (avoidZ && Math.abs(z - cableZ(x)) < avoidZ[1] && x > avoidZ[0] - 999) continue;
      const s = 0.08 + Math.pow(rand(i * 11 + seed), 3) * 0.9;
      out.push({ p: [x, seabedH(x, z) - s * 0.25, z], s, r: rand(i * 13) * 6 });
    }
    return out;
  }, [n, seed, area, avoidZ]);
  return (
    <group>
      {list.map((r, i) => (
        <mesh key={i} geometry={geo} material={mat} position={r.p} scale={r.s} rotation={[0, r.r, 0]} />
      ))}
    </group>
  );
};

/* ---------- cable ---------- */
export const CABLE_R = 0.032;
export const cableZ = (x: number) => 0.9 * Math.sin(x * 0.07 + 0.4) + 0.35 * Math.sin(x * 0.19);

const armourTex = () =>
  canvasTex("armour", 512, 128, (ctx, w, h) => {
    ctx.fillStyle = "#151617";
    ctx.fillRect(0, 0, w, h);
    // helical serving: diagonal strands
    for (let k = -h; k < w + h; k += 16) {
      const g = ctx.createLinearGradient(k, 0, k + 12, 0);
      g.addColorStop(0, "#0d0e0f");
      g.addColorStop(0.5, "#2b2d2f");
      g.addColorStop(1, "#0d0e0f");
      ctx.strokeStyle = g;
      ctx.lineWidth = 11;
      ctx.beginPath();
      ctx.moveTo(k, 0);
      ctx.lineTo(k + h * 0.9, h);
      ctx.stroke();
    }
    // silt / growth specks
    for (let i = 0; i < 900; i++) {
      const x = rand(i) * w,
        y = rand(i + 99) * h;
      ctx.fillStyle = `rgba(${150 + rand(i + 5) * 40},${140 + rand(i + 6) * 40},${110},${0.08 + rand(i + 7) * 0.22})`;
      ctx.fillRect(x, y, 2 + rand(i + 8) * 3, 1 + rand(i + 9) * 2);
    }
  });

/** cable path on the seabed; `lift(x)` raises it (anchor hook) */
export const cablePoints = (x0: number, x1: number, n: number, lift?: (x: number) => [number, number], r = CABLE_R) => {
  const pts: THREE.Vector3[] = [];
  for (let i = 0; i <= n; i++) {
    const x = x0 + ((x1 - x0) * i) / n;
    const z = cableZ(x);
    const [dy, dz] = lift ? lift(x) : [0, 0];
    pts.push(new THREE.Vector3(x, seabedLow(x, z + dz) + r * 0.6 + dy, z + dz));
  }
  return pts;
};

export const Cable: React.FC<{ t: number; x0?: number; x1?: number; lift?: (x: number) => [number, number]; liftKey?: string; r?: number }> = ({ t, x0 = -45, x1 = 45, lift, liftKey = "", r = CABLE_R }) => {
  const geo = useMemo(() => {
    const c = new THREE.CatmullRomCurve3(cablePoints(x0, x1, Math.ceil((x1 - x0) * 3), lift, r));
    return new THREE.TubeGeometry(c, Math.ceil((x1 - x0) * 12), r, 14, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [x0, x1, liftKey, r]);
  const mat = useMemo(() => {
    const tx = armourTex().clone();
    tx.needsUpdate = true;
    tx.repeat.set((x1 - x0) / (0.12 * (r / CABLE_R)), 1);
    return causticMat({ map: tx, color: "#ffffff", roughness: 0.55, metalness: 0.15 }, 0.55);
  }, [x0, x1]);
  useLayoutEffect(() => {
    mat.userData.uni.uTime.value = t;
  });
  return <mesh geometry={geo} material={mat} castShadow />;
};

/** sand berm burying the cable, growing from x=xa toward x=xb as k goes 0..1 */
export const BurialMound: React.FC<{ t: number; xa: number; xb: number; k: number }> = ({ t, xa, xb, k }) => {
  const geo = useMemo(() => {
    const nx = Math.ceil(Math.abs(xb - xa) * 14);
    const nw = 18;
    const pos: number[] = [];
    const idx: number[] = [];
    for (let i = 0; i <= nx; i++) {
      const x = xa + ((xb - xa) * i) / nx;
      const z0 = cableZ(x);
      for (let j = 0; j <= nw; j++) {
        const s = (j / nw - 0.5) * 0.5;
        const z = z0 + s;
        const h = 0.085 * Math.exp(-Math.pow(s / 0.11, 2)) + 0.004 * Math.sin(x * 23 + j);
        const base = seabedH(x, z) + (seabedLow(x, z) - seabedH(x, z)) * Math.exp(-Math.pow(s / 0.09, 2));
        pos.push(x, base + h - 0.004, z);
      }
    }
    for (let i = 0; i < nx; i++)
      for (let j = 0; j < nw; j++) {
        const a = i * (nw + 1) + j;
        const b = a + nw + 1;
        idx.push(a, b, a + 1, b, b + 1, a + 1);
      }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    // world-space UVs so sand texture matches the floor
    const uv: number[] = [];
    for (let i = 0; i < pos.length; i += 3) uv.push(pos[i] / 3, -pos[i + 2] / 3);
    g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  }, [xa, xb]);
  const mat = useMemo(() => {
    const tx = sandTex().clone();
    tx.needsUpdate = true;
    return causticMat({ map: tx, color: "#a69f86", roughness: 1, side: THREE.DoubleSide }, 0.8);
  }, []);
  useLayoutEffect(() => {
    mat.userData.uni.uTime.value = t;
    const total = geo.index ? geo.index.count : 0;
    const per = 18 * 6;
    geo.setDrawRange(0, Math.floor((total * Math.max(0, Math.min(1, k))) / per) * per);
  });
  return <mesh geometry={geo} material={mat} />;
};

/* ---------- marine snow (deterministic, soft round points) ---------- */
export const MarineSnow: React.FC<{ t: number; center: [number, number, number]; n?: number; box?: number; size?: number; opacity?: number }> = ({ t, center, n = 1600, box = 16, size = 0.012, opacity = 0.75 }) => {
  const { geo, mat } = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const p: number[] = [];
    const s: number[] = [];
    for (let i = 0; i < n; i++) {
      p.push(rand(i) * box, rand(i + 5000) * box * 0.6, rand(i + 9000) * box);
      s.push(rand(i + 13000));
    }
    g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute("aSeed", new THREE.Float32BufferAttribute(s, 1));
    const m = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      fog: true,
      uniforms: { ...THREE.UniformsLib.fog, uTime: { value: 0 }, uC: { value: new THREE.Vector3() }, uBox: { value: box }, uSize: { value: size }, uOp: { value: opacity } },
      vertexShader: `attribute float aSeed; uniform float uTime; uniform vec3 uC; uniform float uBox; uniform float uSize; varying float vA;
        #include <fog_pars_vertex>
        void main(){
          vec3 b = vec3(uBox, uBox*0.6, uBox);
          vec3 drift = vec3(0.05 + aSeed*0.04, -0.035 - aSeed*0.03, 0.02) * uTime + vec3(sin(uTime*0.7 + aSeed*30.0), cos(uTime*0.5 + aSeed*17.0), 0.0) * 0.04;
          vec3 q = mod(position + drift - (uC - b*0.5), b) + (uC - b*0.5);
          vec3 e = min(q - (uC - b*0.5), (uC + b*0.5) - q) / b;
          vA = smoothstep(0.0, 0.12, min(min(e.x, e.y), e.z));
          vec4 mvPosition = modelViewMatrix * vec4(q, 1.0);
          gl_PointSize = uSize * (0.6 + aSeed) * 900.0 / -mvPosition.z;
          gl_Position = projectionMatrix * mvPosition;
          #include <fog_vertex>
        }`,
      fragmentShader: `uniform float uOp; varying float vA;
        #include <fog_pars_fragment>
        void main(){ vec2 d = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.0, length(d)); gl_FragColor = vec4(vec3(0.82, 0.93, 0.92), a * vA * uOp);
          #include <fog_fragment>
        }`,
    });
    return { geo: g, mat: m };
  }, [n, box, size, opacity]);
  useLayoutEffect(() => {
    mat.uniforms.uTime.value = t;
    mat.uniforms.uC.value.set(...center);
  });
  return <points geometry={geo} material={mat} frustumCulled={false} />;
};

/** god rays from the surface */
export const Rays: React.FC<{ t: number; center: [number, number, number]; spread?: number; opacity?: number }> = ({ t, center, spread = 30, opacity = 0.22 }) => {
  const tx = useMemo(
    () =>
      canvasTex("ray", 128, 256, (ctx, w, h) => {
        const g = ctx.createLinearGradient(0, 0, 0, h);
        g.addColorStop(0, "rgba(210,245,255,0.9)");
        g.addColorStop(1, "rgba(210,245,255,0)");
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, w, h);
        const s = ctx.createLinearGradient(0, 0, w, 0);
        s.addColorStop(0, "rgba(0,0,0,1)");
        s.addColorStop(0.5, "rgba(0,0,0,0)");
        s.addColorStop(1, "rgba(0,0,0,1)");
        ctx.globalCompositeOperation = "destination-out";
        ctx.fillStyle = s;
        ctx.fillRect(0, 0, w, h);
      }),
    [],
  );
  return (
    <group position={center}>
      {Array.from({ length: 12 }).map((_, i) => (
        <mesh key={i} position={[(rand(i) - 0.5) * spread, 9, (rand(i + 4) - 0.5) * spread * 0.6 - 6]} rotation={[0.05, (rand(i + 9) - 0.5) * 0.8, 0.18 + (rand(i + 2) - 0.5) * 0.12]}>
          <planeGeometry args={[1.2 + rand(i + 2) * 3, 26]} />
          <meshBasicMaterial map={tx} transparent opacity={opacity * (0.6 + 0.4 * Math.sin(t * 0.6 + i * 1.7))} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} />
        </mesh>
      ))}
    </group>
  );
};

/* ---------- ship anchor (Hall stockless) with chain ---------- */
export const Anchor: React.FC<{ position: [number, number, number]; yaw?: number; tilt?: number; scale?: number; chainDir?: [number, number, number] }> = ({ position, yaw = 0, tilt = 0, scale = 1, chainDir = [0, 1, 1] }) => {
  const mat = useMemo(() => {
    const tx = canvasTex("rust", 256, 256, (ctx, w, h) => {
      const img = ctx.createImageData(w, h);
      for (let y = 0; y < h; y++)
        for (let x = 0; x < w; x++) {
          const i = (y * w + x) * 4;
          const n = fbm(x / 18, y / 18, 4);
          const r = n > 0.55 ? 1 : 0;
          img.data[i] = 52 + r * 60 + n * 30;
          img.data[i + 1] = 48 + r * 28 + n * 20;
          img.data[i + 2] = 44 + r * 8 + n * 14;
          img.data[i + 3] = 255;
        }
      ctx.putImageData(img, 0, 0);
    });
    return causticMat({ map: tx, roughness: 0.85, metalness: 0.35 }, 0.5);
  }, []);
  const fluke = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(0, 0);
    s.lineTo(0.42, 0.15);
    s.lineTo(0.5, 1.05);
    s.lineTo(0.14, 0.95);
    s.lineTo(0, 0.25);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth: 0.12, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 2 });
    g.translate(0, 0, -0.06);
    return g;
  }, []);
  const link = useMemo(() => new THREE.TorusGeometry(0.1, 0.034, 8, 18).scale(1, 1.55, 1), []);
  // chain direction is given in WORLD space; convert into the anchor's local frame (inverse of rotation [tilt, yaw, 0])
  const inv = new THREE.Quaternion().setFromEuler(new THREE.Euler(tilt, yaw, 0)).invert();
  const dir = new THREE.Vector3(...chainDir).normalize().applyQuaternion(inv);
  const down = new THREE.Vector3(0, -1, 0).applyQuaternion(inv);
  const links = 30;
  const step = 0.27;
  const pts: THREE.Vector3[] = [];
  for (let i = 0; i <= links; i++) {
    const u = i / links;
    pts.push(new THREE.Vector3(0, 2.32, 0).add(dir.clone().multiplyScalar(i * step)).add(down.clone().multiplyScalar(Math.sin(u * Math.PI) * 0.55)));
  }
  return (
    <group position={position} rotation={[tilt, yaw, 0]} scale={scale}>
      {/* crown */}
      <mesh material={mat} position={[0, 0.18, 0]}>
        <boxGeometry args={[0.9, 0.34, 0.5]} />
      </mesh>
      {/* flukes */}
      <mesh geometry={fluke} material={mat} position={[0.2, 0.1, 0]} rotation={[0, 0, -2.2]} />
      <mesh geometry={fluke} material={mat} position={[-0.2, 0.1, 0]} rotation={[0, Math.PI, -2.2]} />
      {/* shank */}
      <mesh material={mat} position={[0, 1.2, 0]}>
        <boxGeometry args={[0.24, 1.9, 0.2]} />
      </mesh>
      {/* shackle */}
      <mesh material={mat} position={[0, 2.25, 0]} rotation={[0, Math.PI / 2, 0]}>
        <torusGeometry args={[0.16, 0.05, 10, 20]} />
      </mesh>
      {/* chain, sagging, each link oriented along the chain and alternately turned 90° */}
      {pts.slice(0, -1).map((p, i) => {
        const d = pts[i + 1].clone().sub(p).normalize();
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d);
        if (i % 2) q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2));
        const m = p.clone().add(pts[i + 1]).multiplyScalar(0.5);
        return <mesh key={i} geometry={link} material={mat} position={m} quaternion={q} />;
      })}
    </group>
  );
};

/** sediment cloud kicked up (soft additive-free puffs) */
export const Silt: React.FC<{ t: number; at: [number, number, number]; k: number; seed?: number }> = ({ t, at, k, seed = 1 }) => {
  const tx = useMemo(
    () =>
      canvasTex("puff", 128, 128, (ctx, w, h) => {
        const g = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
        g.addColorStop(0, "rgba(150,150,128,0.5)");
        g.addColorStop(0.6, "rgba(135,140,120,0.16)");
        g.addColorStop(1, "rgba(160,160,140,0)");
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, w, h);
      }),
    [],
  );
  if (k <= 0) return null;
  return (
    <group position={at}>
      {Array.from({ length: 14 }).map((_, i) => {
        const a = rand(i + seed) * Math.PI * 2;
        const r = (0.2 + rand(i * 3 + seed) * 1.2) * k;
        const s = (0.35 + rand(i * 5 + seed) * 0.8) * (0.4 + k);
        return (
          <sprite key={i} position={[Math.cos(a) * r, 0.06 + rand(i * 7) * 0.22 * k + 0.05 * Math.sin(t * 0.8 + i), Math.sin(a) * r * 0.6]} scale={[s * 1.4, s * 0.55, 1]}>
            <spriteMaterial map={tx} transparent opacity={0.32 * Math.min(1, k * 1.4) * (1 - k * 0.5)} depthWrite={false} />
          </sprite>
        );
      })}
    </group>
  );
};

/** light pulses travelling along the cable (illustration of data as light):
    one sleeve slightly larger than the cable, lit by moving comet-like streaks in the shader */
export const CablePulses: React.FC<{ t: number; x0: number; x1: number; k: number; speed?: number; count?: number }> = ({ t, x0, x1, k, speed = 7, count = 16 }) => {
  const { geo, mat } = useMemo(() => {
    const curve = new THREE.CatmullRomCurve3(cablePoints(x0, x1, Math.ceil((x1 - x0) * 3)));
    const len = curve.getLength();
    const g = new THREE.TubeGeometry(curve, Math.ceil((x1 - x0) * 12), CABLE_R * 1.12, 12, false);
    const m = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      toneMapped: false,
      uniforms: { uT: { value: 0 }, uK: { value: 0 }, uLen: { value: len }, uSp: { value: len / count }, uSpeed: { value: speed }, uFog: { value: 0.1 } },
      vertexShader: `varying float vU; varying float vDist; varying vec3 vN; varying vec3 vV;
        void main(){ vU = uv.x; vec4 mv = modelViewMatrix * vec4(position, 1.0); vDist = -mv.z; vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `uniform float uT; uniform float uK; uniform float uLen; uniform float uSp; uniform float uSpeed; uniform float uFog;
        varying float vU; varying float vDist; varying vec3 vN; varying vec3 vV;
        void main(){
          float s = vU * uLen - uT * uSpeed;
          float p = fract(s / uSp);
          float a = pow(p, 6.0) * smoothstep(1.0, 0.975, p) + 0.06 * pow(p, 1.5);
          float rim = 0.55 + 0.45 * pow(1.0 - abs(dot(vN, vV)), 1.5);
          a *= uK * rim * exp(-vDist * uFog);
          gl_FragColor = vec4(vec3(0.55, 0.93, 1.0) * 3.2 * a, a);
        }`,
    });
    return { geo: g, mat: m };
  }, [x0, x1, speed, count]);
  const { scene } = useThree();
  useLayoutEffect(() => {
    mat.uniforms.uT.value = t;
    mat.uniforms.uK.value = k;
    const f = scene.fog as THREE.FogExp2 | null;
    mat.uniforms.uFog.value = f && "density" in f ? f.density * 0.9 : 0.05;
  });
  if (k <= 0) return null;
  return <mesh geometry={geo} material={mat} frustumCulled={false} />;
};
