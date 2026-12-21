import { createContext, useContext } from "react";

export const AuthContext = createContext(null);

// U bilo kojoj komponenti: const { user, login, logout } = useAuth();
export const useAuth = () => useContext(AuthContext);
