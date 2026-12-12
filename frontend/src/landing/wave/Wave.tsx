import { useEffect, useRef, type RefObject } from "react";

import type { VoiceSignal } from "../voice/mic";
import { demoSignal, WaveField } from "./field";
import { createCanvasRenderer, createGlRenderer, type WaveRenderer } from "./renderers";

interface WaveProps {
  /** True while the visitor's microphone drives the wave. */
  isLive: boolean;
  /** Hold the last frame: the shape of the attempt that just ended. */
  frozen: boolean;
  live: RefObject<boolean>;
  read: () => VoiceSignal;
  reducedMotion: boolean;
}

const isSmall = () => window.matchMedia?.("(max-width: 767px)").matches ?? false;

/**
 * The hero's sound wave. WebGL2 wherever the device has it; a 2D canvas when WebGL2
 * is missing or the context is lost. With reduced motion and no microphone, it draws one
 * still frame of the demo pattern instead of animating.
 */
export function Wave({ isLive, frozen, live, read, reducedMotion }: WaveProps) {
  const wrap = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const field = useRef<WaveField | null>(null);
  const renderer = useRef<WaveRenderer | null>(null);

  // Renderer lifecycle.
  useEffect(() => {
    const canvas = canvasRef.current;
    const box = wrap.current;
    if (!canvas || !box) return;
    if (!field.current) {
      field.current = new WaveField();
      field.current.prefill((t) => demoSignal(t));
    }
    let current: HTMLCanvasElement = canvas;
    const make = (): WaveRenderer | null => {
      try {
        return createGlRenderer(current, fallback);
      } catch {
        // The canvas may already be bound to WebGL (a shader failed after the context
        // was made), and then it can't give a 2D context: use a fresh canvas.
        const fresh = current.cloneNode() as HTMLCanvasElement;
        current.replaceWith(fresh);
        current = fresh;
      }
      return current.getContext("2d") ? createCanvasRenderer(current) : null;
    };
    function fallback() {
      // A lost WebGL context can't hand the canvas to 2D, so swap in a fresh canvas.
      const fresh = current.cloneNode() as HTMLCanvasElement;
      current.replaceWith(fresh);
      current = fresh;
      renderer.current?.dispose();
      renderer.current = current.getContext("2d") ? createCanvasRenderer(current) : null;
      size();
    }
    const size = () => {
      const r = box.getBoundingClientRect();
      // Phones get a lighter pixel ratio: the sheet is soft-edged and the GPU is small.
      renderer.current?.resize(r.width, r.height, Math.min(isSmall() ? 1.5 : 2, window.devicePixelRatio || 1));
      if (field.current) renderer.current?.draw(field.current, performance.now() / 1000, false);
    };
    renderer.current = make();
    box.dataset.renderer = renderer.current?.kind ?? "none";
    size();
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(size) : null;
    ro?.observe(box);
    return () => {
      ro?.disconnect();
      renderer.current?.dispose();
      renderer.current = null;
    };
  }, []);

  // Frame loop: runs only while on screen and the tab is visible.
  useEffect(() => {
    const box = wrap.current;
    const f = field.current;
    if (!box || !f) return;
    const animate = isLive || (!reducedMotion && !frozen);
    if (!animate) {
      renderer.current?.draw(f, 0, false);
      box.style.setProperty("--energy", frozen ? "0.2" : "0.5");
      return;
    }
    let raf = 0;
    let last = performance.now();
    let onScreen = true;
    const tick = (now: number) => {
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      const t = now / 1000;
      f.step(dt, live.current ? read() : demoSignal(t), { ripple: !reducedMotion });
      renderer.current?.draw(f, t, !reducedMotion);
      box.style.setProperty("--energy", f.energy.toFixed(3));
      raf = requestAnimationFrame(tick);
    };
    const run = () => {
      cancelAnimationFrame(raf);
      if (onScreen && document.visibilityState === "visible") {
        last = performance.now();
        raf = requestAnimationFrame(tick);
      }
    };
    const io =
      typeof IntersectionObserver !== "undefined"
        ? new IntersectionObserver(([e]) => {
            onScreen = e.isIntersecting;
            run();
          })
        : null;
    io?.observe(box);
    document.addEventListener("visibilitychange", run);
    run();
    return () => {
      cancelAnimationFrame(raf);
      io?.disconnect();
      document.removeEventListener("visibilitychange", run);
    };
  }, [isLive, frozen, reducedMotion, live, read]);

  return (
    <div ref={wrap} className="wave" aria-hidden="true">
      <div className="wave__shadow" />
      <canvas ref={canvasRef} className="wave__canvas" />
    </div>
  );
}
