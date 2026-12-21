import { useEffect, useRef } from "react";
import { io } from "socket.io-client";
import { API_URL, getToken, handleUnauthorized } from "../api/client";

/*
  Jedna WebSocket konekcija ka Engine-u za celu aplikaciju.
  AuthContext je otvara posle prijave i zatvara posle odjave.

  U komponenti:
    useSocketEvent("role_request:new", (req) => ...);
*/
let socket = null;

function getSocket() {
  if (!socket) {
    socket = io(new URL(API_URL).origin, {
      // funkcija: token se cita pri svakom (ponovnom) povezivanju
      auth: (cb) => cb({ token: getToken() }),
      autoConnect: false,
    });
    // admin je obrisao nalog: odjava, kao kad Engine vrati 401
    socket.on("account:deleted", () => {
      socket.disconnect();
      handleUnauthorized("Vaš nalog je obrisan.");
    });
  }
  return socket;
}

export function connectSocket() {
  const s = getSocket();
  s.disconnect(); // novi korisnik = nova konekcija, sa njegovim tokenom
  if (getToken()) s.connect();
}

export function disconnectSocket() {
  if (socket) socket.disconnect();
}

// Slusa dogadjaj dok je komponenta na ekranu
export function useSocketEvent(event, handler) {
  const saved = useRef(handler);
  useEffect(() => {
    saved.current = handler;
  });

  useEffect(() => {
    const s = getSocket();
    const listener = (...args) => saved.current(...args);
    s.on(event, listener);
    return () => s.off(event, listener);
  }, [event]);
}
