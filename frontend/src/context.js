import { createContext, useContext } from "react";
export const Session = createContext(null),
  Basket = createContext(null),
  Notices = createContext(null);
export const useSession = () => useContext(Session),
  useCart = () => useContext(Basket),
  useNotice = () => useContext(Notices);
