import React from "react";

/** Glowing 3D arrow pointing along +Y by default */
export const Arrow3D: React.FC<{
  position: [number, number, number];
  rotation?: [number, number, number];
  color: string;
  length?: number;
  scale?: number;
  opacity?: number;
}> = ({ position, rotation = [0, 0, 0], color, length = 0.6, scale = 1, opacity = 1 }) => (
  <group position={position} rotation={rotation} scale={scale}>
    <mesh position={[0, length / 2, 0]}>
      <cylinderGeometry args={[0.035, 0.035, length, 12]} />
      <meshBasicMaterial color={color} toneMapped={false} transparent opacity={opacity} />
    </mesh>
    <mesh position={[0, length + 0.1, 0]}>
      <coneGeometry args={[0.1, 0.22, 16]} />
      <meshBasicMaterial color={color} toneMapped={false} transparent opacity={opacity} />
    </mesh>
  </group>
);
