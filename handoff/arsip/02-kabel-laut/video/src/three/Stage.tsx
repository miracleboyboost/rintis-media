import React from "react";
import { ThreeCanvas } from "@remotion/three";
import { useVideoConfig } from "remotion";
import { Post } from "./Post";

export const Stage: React.FC<{
  children: React.ReactNode;
  bloom?: number;
  threshold?: number;
  ao?: number;
}> = ({ children, bloom = 0, threshold = 0.92, ao = 0 }) => {
  const { width, height } = useVideoConfig();
  return (
    <ThreeCanvas
      width={width}
      height={height}
      shadows
      camera={{ fov: 40, near: 0.3, far: 30000, position: [0, 2, 10] }}
      gl={{ antialias: true, preserveDrawingBuffer: true }}
      dpr={1}
    >
      {children}
      <Post ao={ao} bloom={bloom} threshold={threshold} />
    </ThreeCanvas>
  );
};
