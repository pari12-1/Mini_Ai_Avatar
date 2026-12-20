import Scene from "./Scene";
import { useAvatar } from "./useAvatar";

export default function AvatarController() {
  // Get current animation from AvatarContext
  const { animation } = useAvatar();

  return (
    <>
      <Scene emotion={animation} />
    </>
  );
}
