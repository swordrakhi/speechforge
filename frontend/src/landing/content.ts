import metrics from "../../../ml/artifacts/metrics.json";
import sample from "./data/sample.json";

export const REPO = "https://github.com/swordrakhi/speechforge";
export const LINKS = {
  repo: REPO,
  modelCard: `${REPO}/blob/main/ml/artifacts/MODEL_CARD.md`,
  architecture: `${REPO}/blob/main/docs/architecture.md`,
  runLocally: `${REPO}#quick-start`,
};
export const AUTHOR = "Sarim Mominkhawaja";

/**
 * Where the app lives. Set VITE_APP_URL to the deployed app; in dev it defaults to the
 * Docker app at localhost:8080/app. The site build (npm run build:site) sets it to /app. With no app (a production build without the variable),
 * the page offers "Run it yourself" (the README's quick start) and no sign-in link.
 */
const appUrl = ((import.meta.env.VITE_APP_URL as string | undefined)?.trim() || (import.meta.env.DEV ? "http://localhost:8080/app" : "")).replace(/\/+$/, "");
export const APP = appUrl ? { signIn: `${appUrl}/login`, register: `${appUrl}/register` } : null;
export const CTA = APP ? { label: "Start practicing", href: APP.register } : { label: "Run it yourself", href: LINKS.runLocally };

/** The sample session and Forge exchange: real output, written by scripts/landing_sample.py. */
export const SAMPLE = sample;

const pct = (x: number) => Math.round(x * 100);
const holdout = metrics.handwritten.holdout;

/**
 * Engineering figures. Model numbers come straight from ml/artifacts/metrics.json;
 * the rest cite their file. Never round up, never add one that isn't measured.
 */
export const FIGURES = {
  // ml/data/CORPUS_STATS.md
  corpus: { total: 12_500, train: metrics.model_meta.n_train, val: 1_000, test: metrics.n_speeches, topics: { train: 49, val: 7, test: 15 } },
  // ml/artifacts/MODEL_CARD.md
  parameters: 4_261_133,
  filler: {
    model: metrics.filler.token_level.model.f1,
    wordList: metrics.filler.token_level.lexicon_baseline.f1,
    ambiguous: pct(metrics.filler.ambiguous_words_accuracy.model),
  },
  cpuP50: Math.round(metrics.latency_cpu.p50_ms),
  // README.md, "Latency": 12 sessions, mock transcriber, laptop CPU
  stopToFeedback: { p50: 11.8, p95: 15.8, max: 17.6, sessions: 12, budget: 2000 },
  roles: {
    generatedF1: metrics.roles.macro_f1,
    handwritten: pct(holdout.accuracy),
    sentences: holdout.n_sentences,
    speeches: holdout.n_speeches,
    correct: Math.round(holdout.accuracy * holdout.n_sentences),
  },
} as const;
