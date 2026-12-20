import { createContext, useContext } from "react";

export const AvatarContext = createContext(null);

export function useAvatar() {
  return useContext(AvatarContext);
}
