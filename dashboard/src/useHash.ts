import { useSyncExternalStore } from "react";

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => {
    window.removeEventListener("hashchange", onChange);
  };
}

/** The part of the address after "#", which names the page. */
export const useHash = () =>
  useSyncExternalStore(subscribe, () => window.location.hash);
