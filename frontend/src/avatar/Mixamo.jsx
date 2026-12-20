import { useRef, useEffect, useMemo } from "react";
import {
  useGLTF,
  useFBX,
  useAnimations,
} from "@react-three/drei";

export default function Mixamo({ emotion = "Idle" }) {
  const group = useRef();
  const currentAction = useRef();

  // ==========================================================
  // Avatar Model
  // ==========================================================

  const { scene } = useGLTF("/avatar/standing_waving.glb");

  // ==========================================================
  // Load Animations
  // ==========================================================

  const idle = useFBX("/animations/Standing_waving.fbx");
  const happy = useFBX("/animations/Happy.fbx");
  const thinking = useFBX("/animations/Thinking.fbx");
  const sad = useFBX("/animations/Sad.fbx");
  const angry = useFBX("/animations/Angry.fbx");
  const speaking = useFBX("/animations/Speaking.fbx");

  const clips = useMemo(() => [
    [idle, "Idle"],
    [happy, "Happy"],
    [thinking, "Thinking"],
    [sad, "Sad"],
    [angry, "Angry"],
    [speaking, "Speaking"],
  ].flatMap(([asset, name]) => {
    const clip = asset.animations[0]?.clone();
    if (!clip) return [];
    clip.name = name;
    return [clip];
  }), [idle, happy, thinking, sad, angry, speaking]);

  const { actions } = useAnimations(clips, group);

  // ==========================================================
  // Enable Shadows
  // ==========================================================

  useEffect(() => {
    scene.traverse((child) => {
      if (child.isMesh) {
        child.castShadow = true;
        child.receiveShadow = true;
      }
    });
  }, [scene]);

  // ==========================================================
  // Play Animation
  // ==========================================================

  useEffect(() => {
    if (!actions) return;

    const nextAction = actions[emotion] || actions["Idle"];

    if (!nextAction) {
      console.warn(`Animation '${emotion}' not found.`);
      return;
    }

    // Stop previous animation
    if (
      currentAction.current &&
      currentAction.current !== nextAction
    ) {
      currentAction.current.fadeOut(0.3);
    }

    nextAction.reset();
    nextAction.setEffectiveWeight(1);
    nextAction.setEffectiveTimeScale(1);
    nextAction.fadeIn(0.3);
    nextAction.play();

    currentAction.current = nextAction;

  }, [emotion, actions]);

  // ==========================================================
  // Render Avatar
  // ==========================================================

  return (
    <group
      ref={group}
      position={[0, 0.7, 0]}
      rotation={[-Math.PI / 2, 0, 0]}
      scale={[0.7, 0.7, 0.7]}
    >
      <primitive object={scene} />
    </group>
  );
}

// ==========================================================
// Preload Avatar
// ==========================================================

useGLTF.preload("/avatar/standing_waving.glb");
