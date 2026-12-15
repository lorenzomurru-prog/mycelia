"use client";

import { useEffect } from "react";
import { BASE } from "@/lib/base";

/** Registra il service worker (solo nell'app pubblicata, non in sviluppo). */
export function Offline() {
  useEffect(() => {
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) {
      navigator.serviceWorker.register(`${BASE}/sw.js`, { scope: `${BASE}/` }).catch(() => {});
    }
  }, []);
  return null;
}
