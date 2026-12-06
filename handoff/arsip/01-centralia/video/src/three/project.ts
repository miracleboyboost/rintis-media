import * as THREE from "three";
import { HEIGHT, WIDTH } from "../theme";

export type Cam = { pos: [number, number, number]; look: [number, number, number]; fov: number };

/** Project a world point to screen pixels for a camera defined like CameraRig */
export const project = (p: [number, number, number], cam: Cam) => {
  const c = new THREE.PerspectiveCamera(cam.fov, WIDTH / HEIGHT, 0.05, 400);
  c.position.set(...cam.pos);
  c.lookAt(...cam.look);
  c.updateMatrixWorld(true);
  const v = new THREE.Vector3(...p).project(c);
  return { x: (v.x * 0.5 + 0.5) * WIDTH, y: (-v.y * 0.5 + 0.5) * HEIGHT };
};
