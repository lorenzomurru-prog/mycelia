import type { ReactNode } from "react";

/** Riquadro con i quattro angoli a mirino, il motivo del logo. */
export function Mirino({ children, className = "" }: { children: ReactNode; className?: string }) {
  const angolo = "absolute h-7 w-7 border-crema";
  return (
    <div className={`relative ${className}`}>
      <span aria-hidden className={`${angolo} left-0 top-0 rounded-tl-2xl border-l-2 border-t-2`} />
      <span aria-hidden className={`${angolo} right-0 top-0 rounded-tr-2xl border-r-2 border-t-2`} />
      <span aria-hidden className={`${angolo} bottom-0 left-0 rounded-bl-2xl border-b-2 border-l-2`} />
      <span aria-hidden className={`${angolo} bottom-0 right-0 rounded-br-2xl border-b-2 border-r-2`} />
      {children}
    </div>
  );
}
