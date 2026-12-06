import React, { useMemo } from "react";
import * as THREE from "three";
import { useFrame, useThree } from "@react-three/fiber";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { ShaderPass } from "three/examples/jsm/postprocessing/ShaderPass.js";
import { FXAAShader } from "three/examples/jsm/shaders/FXAAShader.js";
// @ts-expect-error no types shipped
import { N8AOPass } from "n8ao";

/**
 * Clean, flicker-free output:
 *  - multisampled (MSAA x4) scene render target -> smooth edges on thin geometry (trees, rails, wires)
 *  - optional full-resolution ambient occlusion with deterministic noise (no half-res shimmer)
 *  - SMAA after tone mapping to remove remaining stair-steps
 */
export const Post: React.FC<{ ao?: number; aoRadius?: number; bloom?: number; threshold?: number }> = ({
  ao = 0,
  aoRadius = 0.8,
  bloom = 0,
  threshold = 0.95,
}) => {
  const { gl, scene, camera, size } = useThree();
  const composer = useMemo(() => {
    const rt = new THREE.WebGLRenderTarget(size.width, size.height, { type: THREE.HalfFloatType, samples: 4 });
    const c = new EffectComposer(gl, rt);
    if (ao > 0) {
      const n8 = new N8AOPass(scene, camera, size.width, size.height);
      n8.configuration.aoRadius = aoRadius;
      n8.configuration.distanceFalloff = 1.0;
      n8.configuration.intensity = ao;
      n8.configuration.aoSamples = 16;
      n8.configuration.denoiseSamples = 8;
      n8.configuration.denoiseRadius = 10;
      n8.configuration.halfRes = false;
      n8.configuration.gammaCorrection = false;
      n8.configuration.accumulate = false;
      c.addPass(n8);
    } else {
      c.addPass(new RenderPass(scene, camera));
    }
    if (bloom > 0) c.addPass(new UnrealBloomPass(new THREE.Vector2(size.width / 2, size.height / 2), bloom, 0.5, threshold));
    c.addPass(new OutputPass());
    const fxaa = new ShaderPass(FXAAShader);
    fxaa.material.uniforms["resolution"].value.set(1 / size.width, 1 / size.height);
    c.addPass(fxaa);
    return c;
  }, [gl, scene, camera, size.width, size.height, ao, aoRadius, bloom, threshold]);
  useFrame(() => composer.render(), 1);
  return null;
};
