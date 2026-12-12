import { AUTHOR, CTA, LINKS } from "../content";
import { Icon, Mark } from "../parts";

export function Close() {
  return (
    <section className="relative isolate overflow-hidden bg-stage-500 text-stage-950" aria-labelledby="close-h">
      {/* Anchored to the bottom so the white heading never sits on the pale letters. */}
      <div className="giant drift absolute -right-[3vw] bottom-[9rem] -z-10 md:bottom-[-0.06em] text-[42vw] text-stage-400 md:text-[30vw]" aria-hidden="true">
        Again
      </div>
      <div className="mx-auto max-w-[90rem] px-5 pt-32 pb-24 md:px-10 md:pt-48 md:pb-32">
        <h2 id="close-h" className="display max-w-[11ch] text-[clamp(3rem,1.4rem+5vw,6rem)] text-white">
          Say it again. Better.
        </h2>
        <p className="measure mt-6 max-w-[40ch] text-[1.125rem] font-medium">
          Practice is the whole trick. Run the same speech, fix one thing, watch the numbers move.
        </p>
        <div className="mt-10 flex flex-wrap gap-3">
          <a className="btn-white min-h-14 px-7 text-base" href={CTA.href}>
            {CTA.label}
            <Icon name="arrowOut" size={20} />
          </a>
          <a className="btn-line min-h-14 px-7 text-base" href={LINKS.repo}>
            <Icon name="github" size={20} />
            View the source
          </a>
        </div>
      </div>

      <footer className="mx-auto flex max-w-[90rem] flex-col gap-6 border-t border-stage-950/20 px-5 py-8 text-[0.9375rem] md:flex-row md:items-center md:justify-between md:px-10">
        <p className="flex items-center gap-3">
          <Mark size={26} />
          <span>
            <span className="title text-[1.125rem]">SpeechForge</span>
            <span className="mx-2" aria-hidden="true">
              ·
            </span>
            Built by {AUTHOR}
          </span>
        </p>
        <ul className="flex flex-wrap gap-x-6 gap-y-2 font-medium">
          <li>
            <a href={LINKS.repo}>Source</a>
          </li>
          <li>
            <a href={LINKS.modelCard}>Model card</a>
          </li>
          <li>
            <a href={LINKS.architecture}>Architecture</a>
          </li>
        </ul>
      </footer>
    </section>
  );
}
