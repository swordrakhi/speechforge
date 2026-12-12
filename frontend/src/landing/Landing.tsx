import { Close } from "./sections/Close";
import { Engineering } from "./sections/Engineering";
import { Forge } from "./sections/Forge";
import { Hero } from "./sections/Hero";
import { Practice } from "./sections/Practice";

/** The public landing page: a standalone build (vite.landing.config.ts) that needs no backend. */
export function Landing() {
  return (
    <>
      <a
        href="#practice"
        className="ui sr-only rounded-full bg-white px-4 py-2 text-[0.8125rem] text-stage-950 focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50"
      >
        Skip to content
      </a>
      <main>
        <Hero />
        <Practice />
        <Forge />
        <Engineering />
        <Close />
      </main>
    </>
  );
}
