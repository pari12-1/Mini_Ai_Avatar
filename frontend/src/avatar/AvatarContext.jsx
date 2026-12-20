import { useState } from "react";
import { AvatarContext } from "./useAvatar";

export function AvatarProvider({ children }) {
  const [animation, setAnimation] = useState("Idle");

  return (
    <AvatarContext.Provider
      value={{
        animation,
        setAnimation,

      }}
    >
      {children}
    </AvatarContext.Provider>
  );
}
