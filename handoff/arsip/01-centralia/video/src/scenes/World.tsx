import React, { useMemo } from "react";
import * as THREE from "three";
import { Era, Graves, Ground, HillChurch, House, Houses, Poles, Roads, School, Season, Storefront, BrickChurch, DOWNTOWN, Trees, treeLayout, useMats, Car, carColor, STREETS, ROAD_W, Mats } from "../three/Town";
import { Block, blockClip, pitDig } from "../three/Section";
import { ip, rand } from "../theme";
import { KEEP } from "../three/Town";
const nowGone = (h: House) => (KEEP.has(h.id) ? 0 : 1);

/** the whole town for one era/season; optional clip to the cut-away block */
export const TownWorld: React.FC<{
  era: Era;
  season?: Season;
  block?: Block | null;
  gone?: (h: House) => number;
  wires?: boolean;
  cars?: boolean;
  dig?: boolean;
  matsOut?: (m: Mats) => void;
  groundHole?: [number, number, number] | null; // [x, z, half] square removed from the big ground
  skipHouses?: number[];
  hideTrees?: (x: number, z: number) => boolean;
  landmarkGone?: number;
}> = ({ era, season = "summer", block = null, gone, wires = false, cars = false, dig = false, matsOut, groundHole = null, skipHouses, hideTrees, landmarkGone = 0 }) => {
  const goneFn = gone ?? (era === "now" ? nowGone : undefined);
  const clip = useMemo(() => (block ? blockClip(block) : null), [block]);
  const mats = useMats(clip, season, era);
  matsOut?.(mats);
  const inB = useMemo(() => (block ? (x: number, z: number, m = 8) => x > block.x0 + m && x < block.x1 - m && z > block.z0 + m && z < block.z1 - m : () => true), [block]);
  const trees = useMemo(() => treeLayout(era).filter((t) => inB(t.x, t.z, 6) && !(hideTrees && hideTrees(t.x, t.z)) && !(dig && pitDig(t.x, t.z) < -0.2)), [era, inB, hideTrees, dig]);
  const filter = useMemo(() => (h: House) => inB(h.x, h.z, 9), [inB]);
  const ground = useMemo(() => {
    if (!groundHole) return mats.ground;
    const m = mats.ground.clone();
    const [x, z, s] = groundHole;
    m.clippingPlanes = [new THREE.Plane(new THREE.Vector3(1, 0, 0), -(x - s)), new THREE.Plane(new THREE.Vector3(-1, 0, 0), x + s), new THREE.Plane(new THREE.Vector3(0, 0, 1), -(z - s)), new THREE.Plane(new THREE.Vector3(0, 0, -1), z + s)];
    m.clipIntersection = true;
    return m;
  }, [groundHole, mats]);
  const gm = useMemo(() => ({ ...mats, ground }), [mats, ground]);
  const old = era !== "now";
  return (
    <>
      {block ? <BlockGround mats={mats} b={block} dig={dig} season={season} /> : <Ground mats={gm} season={season} />}
      <Roads mats={mats} walks />
      <Houses mats={mats} filter={filter} gone={goneFn} skip={skipHouses} />
      <Trees mats={mats} list={trees} season={season} />
      <Poles mats={mats} wires={wires} />
      {inB(70, -430) && <HillChurch mats={mats} />}
      {inB(40, -420) && <Graves mats={mats} />}
      {old && DOWNTOWN.filter((d) => inB(d.p[0], d.p[2], 10)).map((d, i) => <Storefront key={i} mats={mats} position={d.p} yaw={d.yaw} h={d.h} awning={d.awn} sink={ip(landmarkGone, [i / 40, i / 40 + 0.08], [0, 16])} />)}
      {old && inB(-105, -30, 20) && landmarkGone < 0.95 && <BrickChurch mats={mats} sink={ip(landmarkGone, [0.8, 0.95], [0, 40])} />}
      {old && inB(176, 115, 22) && <School mats={mats} sink={ip(landmarkGone, [0.5, 0.6], [0, 12])} />}
      {cars && <ParkedCars inB={inB} />}
    </>
  );
};

/** ground plate for a cut-away block (fine mesh so the strip-mine pit reads) */
const BlockGround: React.FC<{ mats: Mats; b: Block; dig: boolean; season: Season }> = ({ mats, b, dig }) => {
  const geo = useMemo(() => {
    const W = b.x1 - b.x0;
    const L = b.z1 - b.z0;
    const g = new THREE.PlaneGeometry(W, L, Math.round(W / 2.5), Math.round(L / 2.5));
    g.rotateX(-Math.PI / 2);
    g.translate((b.x0 + b.x1) / 2, 0, (b.z0 + b.z1) / 2);
    const p = g.attributes.position;
    const col = new Float32Array(p.count * 3);
    const uv = new Float32Array(p.count * 2);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i);
      const z = p.getZ(i);
      const d = dig ? pitDig(x, z) : 0;
      p.setY(i, d);
      const k = Math.min(1, -d / 1.2);
      col[i * 3] = 1 + (0.92 - 1) * k;
      col[i * 3 + 1] = 1 + (0.62 - 1) * k;
      col[i * 3 + 2] = 1 + (0.5 - 1) * k;
      uv[i * 2] = x / 24;
      uv[i * 2 + 1] = z / 24;
    }
    g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    g.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    g.computeVertexNormals();
    return g;
  }, [b, dig]);
  return <mesh geometry={geo} material={mats.ground} receiveShadow />;
};

const ParkedCars: React.FC<{ inB: (x: number, z: number, m?: number) => boolean }> = ({ inB }) => {
  const list = useMemo(() => {
    const out: { p: [number, number, number]; yaw: number; c: string }[] = [];
    let i = 0;
    for (let z = -50; z < 150; z += 9 + rand(i) * 8) {
      i++;
      if (rand(i * 3) < 0.35) continue;
      const side = rand(i * 7) < 0.5 ? -1 : 1;
      out.push({ p: [side * (ROAD_W / 2 - 1.2), 0, z], yaw: side < 0 ? Math.PI : 0, c: carColor(i) });
    }
    for (const s of STREETS)
      for (let x = -200; x < 200; x += 14 + rand(i) * 20) {
        i++;
        if (rand(i * 5) < 0.55) continue;
        out.push({ p: [x, 0, s + (rand(i) < 0.5 ? -1 : 1) * (ROAD_W / 2 - 1.2)], yaw: Math.PI / 2, c: carColor(i + 3) });
      }
    return out.filter((c) => inB(c.p[0], c.p[2], 4));
  }, [inB]);
  return (
    <>
      {list.map((c, i) => (
        <Car key={i} position={c.p} yaw={c.yaw} color={c.c} />
      ))}
    </>
  );
};
