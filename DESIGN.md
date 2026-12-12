---
name: SpeechForge
description: AI public-speaking coach for debate and speech students.
colors:
  canvas: "#f6f7f9"
  surface: "#ffffff"
  sunken: "#eef0f4"
  line: "#dfe3ea"
  ink: "#141a24"
  muted: "#5b6474"
  faint: "#8a93a3"
  accent: "#2552d0"
  accent-strong: "#1b3fa6"
  accent-soft: "#e6ecfb"
  good: "#157f4a"
  good-soft: "#e3f4ea"
  warn: "#a35a00"
  warn-soft: "#fdf0dc"
  bad: "#b42335"
  bad-soft: "#fbe6e9"
  series-1: "#257de0"
  series-2: "#f47230"
  series-3: "#00b894"
  series-4: "#f2a600"
  meter-track: "#cce3fd"
  grid: "#e7e7e7"
  axis: "#c2c2c2"
  filler-mark: "#fde3c8"
  stage-50: "#eef9ff"
  stage-100: "#d9f1ff"
  stage-200: "#ace2ff"
  stage-300: "#7acdf7"
  stage-400: "#48b3e4"
  stage-500: "#0398cd"
  stage-600: "#0679a9"
  stage-700: "#016086"
  stage-800: "#034562"
  stage-900: "#012d41"
  stage-950: "#001926"
  stage-975: "#000e18"
  stage-white: "#ffffff"
typography:
  display:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "3.75rem"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 600
    lineHeight: "2.25rem"
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: "2rem"
    letterSpacing: "-0.025em"
  heading:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1rem"
    fontWeight: 600
    lineHeight: "1.5rem"
  body:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: "1.25rem"
  body-reading:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: "2rem"
  control:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: "1.25rem"
  control-lg:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1rem"
    fontWeight: 500
    lineHeight: "1.5rem"
  label:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: "1rem"
    letterSpacing: "0.025em"
  caption:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.6875rem"
    fontWeight: 400
    lineHeight: "1rem"
  stage-display:
    fontFamily: "Archivo, Arial Narrow, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(3rem, 1.6rem + 4.6vw, 5.75rem)"
    fontWeight: 860
    lineHeight: 0.9
    letterSpacing: "-0.005em"
    fontVariation: "\"wdth\" 62"
  stage-giant:
    fontFamily: "Archivo, Arial Narrow, ui-sans-serif, system-ui, sans-serif"
    fontSize: "37vw"
    fontWeight: 900
    lineHeight: 0.78
    letterSpacing: "-0.015em"
    fontVariation: "\"wdth\" 62"
  stage-figure:
    fontFamily: "Archivo, Arial Narrow, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(4rem, 2.6rem + 4.4vw, 6rem)"
    fontWeight: 880
    lineHeight: 0.85
    letterSpacing: "-0.01em"
    fontFeature: "\"tnum\", \"lnum\""
    fontVariation: "\"wdth\" 62"
  stage-title:
    fontFamily: "Archivo, Arial Narrow, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(1.75rem, 1.2rem + 1.6vw, 2.5rem)"
    fontWeight: 760
    lineHeight: 1.05
    letterSpacing: "-0.01em"
    fontVariation: "\"wdth\" 75"
  stage-ui:
    fontFamily: "Archivo, Arial Narrow, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 700
    letterSpacing: "0.06em"
    fontVariation: "\"wdth\" 87"
  stage-lead:
    fontFamily: "Archivo, Arial Narrow, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 500
    lineHeight: 1.375
  stage-body:
    fontFamily: "Archivo, Arial Narrow, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.6
  stage-caption:
    fontFamily: "Archivo, Arial Narrow, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.375
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
  xl: "12px"
  full: "9999px"
  stage-window: "14px"
  stage-panel: "16px"
spacing:
  "1": "4px"
  "1.5": "6px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "6": "24px"
  "8": "32px"
  stage-gutter: "20px"
  stage-gutter-md: "40px"
  stage-section: "112px"
  stage-section-md: "160px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "#ffffff"
    typography: "{typography.control}"
    rounded: "{rounded.lg}"
    padding: "8px 16px"
  button-primary-hover:
    backgroundColor: "{colors.accent-strong}"
  button-record:
    backgroundColor: "{colors.accent}"
    textColor: "#ffffff"
    typography: "{typography.control-lg}"
    rounded: "{rounded.lg}"
    padding: "12px 24px"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.control}"
    rounded: "{rounded.lg}"
    padding: "8px 16px"
  button-secondary-hover:
    backgroundColor: "{colors.sunken}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    typography: "{typography.control}"
    rounded: "{rounded.lg}"
    padding: "8px 16px"
  button-ghost-hover:
    backgroundColor: "{colors.sunken}"
    textColor: "{colors.ink}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.lg}"
    padding: "8px 12px"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.xl}"
    padding: "24px"
  header:
    backgroundColor: "{colors.surface}"
    height: "56px"
  nav-item:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    typography: "{typography.control}"
    rounded: "{rounded.md}"
    padding: "6px 12px"
  nav-item-active:
    backgroundColor: "{colors.accent-soft}"
    textColor: "{colors.accent-strong}"
  alert-bad:
    backgroundColor: "{colors.bad-soft}"
    textColor: "{colors.bad}"
    typography: "{typography.body}"
    rounded: "{rounded.lg}"
    padding: "8px 12px"
  role-chip:
    textColor: "{colors.muted}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
    padding: "0 6px"
  role-chip-claim:
    textColor: "{colors.accent-strong}"
  filler-mark:
    backgroundColor: "{colors.filler-mark}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "0 2px"
  meter-track:
    backgroundColor: "{colors.meter-track}"
    rounded: "{rounded.full}"
    height: "8px"
  meter-fill:
    backgroundColor: "{colors.series-1}"
    rounded: "{rounded.full}"
  stage-button-white:
    backgroundColor: "{colors.stage-white}"
    textColor: "{colors.stage-950}"
    typography: "{typography.stage-ui}"
    rounded: "{rounded.full}"
    padding: "0 24px"
    height: "48px"
  stage-button-white-hover:
    backgroundColor: "{colors.stage-50}"
  stage-button-ink:
    backgroundColor: "{colors.stage-950}"
    textColor: "{colors.stage-white}"
    typography: "{typography.stage-ui}"
    rounded: "{rounded.full}"
    padding: "0 24px"
    height: "48px"
  stage-button-ink-hover:
    backgroundColor: "{colors.stage-800}"
  stage-button-line:
    backgroundColor: "transparent"
    textColor: "{colors.stage-950}"
    typography: "{typography.stage-ui}"
    rounded: "{rounded.full}"
    padding: "0 24px"
    height: "48px"
  stage-button-line-hover:
    backgroundColor: "rgb(0 25 38 / 0.1)"
  stage-window:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.stage-window}"
  stage-tool-card:
    backgroundColor: "{colors.stage-950}"
    textColor: "{colors.stage-200}"
    rounded: "{rounded.stage-panel}"
    padding: "24px"
  stage-pipeline-card:
    backgroundColor: "{colors.stage-white}"
    textColor: "{colors.stage-950}"
    rounded: "{rounded.xl}"
    padding: "14px 16px"
  stage-evidence-chip:
    textColor: "{colors.stage-200}"
    typography: "{typography.stage-ui}"
    rounded: "{rounded.full}"
    padding: "2px 8px"
  stage-pace-meter:
    backgroundColor: "rgb(0 25 38 / 0.15)"
    rounded: "{rounded.full}"
    height: "10px"
---

# Design System: SpeechForge

## Overview

**Creative North Star: "Backstage & Stage"**

SpeechForge has two rooms. **Backstage is the app**: Practice, results, the debate room and History. A student rehearses there with a microphone open and a clock running. Backstage is calm, quiet and exact: a cool gray canvas, white cards, one Podium Blue for the single thing to do next, and measured numbers set large. Nothing moves unless it is reporting something, such as the input level, the pace marker or a meter filling.

**The stage is the public landing page.** It has its own visual world, documented in "The Stage: Landing Page" at the end of this file: bold, energetic and premium, the launch moment that has to impress a recruiter in seconds. It does not pull backstage's color and type forward; each room keeps its own.

The backstage palette and typeface, Podium Blue and the system font, are **the app's own identity**, separate from the stage's. The structural rules are meant to survive any restyle:
- flat, tonal depth;
- the radius scale;
- the split between status colors and chart colors;
- figures in ink;
- the accessibility invariants.

The confirmed anti-reference is "not a study tool or generic SaaS." Honestly, the current backstage look sits close to a clean generic dashboard, and that is the main reason its colors and type are marked provisional.

**Key Characteristics:**
- Calm backstage, loud stage: rehearsal screens recede so the speaker and their numbers lead.
- One accent, used only for the next action and the current location.
- Depth from tonal steps and hairlines, never from shadows.
- Big, semibold, tight numerals for every measured result.
- Charts built to the validated dataviz palette, always with visible figures.
- A separately tuned dark mode, not an inversion.

All Named Rules and Do's and Don'ts describe backstage (the app screens). The stage (landing page) defines its own rules for shadow, gradient, motion, color and type in "The Stage: Landing Page" at the end of this file.

## Colors

The baseline palette is cool and nearly neutral, with one decisive blue and a reserved set of status colors.

### Primary
- **Podium Blue** (#2552d0): the primary action (Start speaking, Score, Sign in), the active navigation tab and segmented option, the focus ring, the logo tile and the "Try this" coaching-tip icon. Dark mode: #7c9cf5.
- **Podium Blue Deep** (#1b3fa6): hover state of primary buttons, and the text of active navigation and claim chips. Dark mode: #a5bcff.
- **Podium Tint** (#e6ecfb): background of the active nav item and segmented option, and info alerts. Dark mode: #1f2b4a.

### Neutral
- **Backstage Gray** (#f6f7f9): the page canvas. Dark mode: #0d1118.
- **Card White** (#ffffff): cards, inputs, the header and secondary buttons. Dark mode: #151b25.
- **Recessed Gray** (#eef0f4): hover fills, the pace-meter track and filled role chips. Dark mode: #1c2431.
- **Hairline** (#dfe3ea): every border and divider. Dark mode: #354157.
- **Night Ink** (#141a24): primary text and all figures. Dark mode: #e8ecf2.
- **Slate** (#5b6474): secondary text, labels, inactive nav and chart ticks. Dark mode: #a3adbd.
- **Mist** (#8a93a3): placeholders and the idle level meter. Dark mode: #747f91.

### Status
- **Good** (#157f4a, soft #e3f4ea), **Warn** (#a35a00, soft #fdf0dc) and **Bad** (#b42335, soft #fbe6e9): alerts, the coaching-tip icons ("Work on this" in Warn, "Nice work" in Good) and the recording time-limit warning. In dark mode they become #5fcf92, #f0b35c and #f2808f, on soft fills #15301f, #33260f and #3a1820.

### Data
- **Chart slots 1–4**: Chart Blue (#257de0), Chart Orange (#f47230), Chart Teal (#00b894), Chart Gold (#f2a600). They are the validated dataviz reference palette, always assigned in this order. Dark mode: #338ced, #e76624, #00a888, #d28e05.
- **Meter Track** (#cce3fd): the track of every meter and the ideal-pace band, a lighter step of Chart Blue. Dark mode: #0e3d7e.
- **Grid** (#e7e7e7) and **Axis** (#c2c2c2): chart gridlines and the zero line or crosshair. Dark mode: #263042 and #474747.
- **Filler Highlight** (#fde3c8): background of filler words in the transcript. Dark mode: #5a3412.

### Named Rules
**The One Accent Rule.** Podium Blue is the only brand hue backstage. It marks the next action and the current location. Its few other uses, the "Try this" tip icon and claim chips, always carry a text label. Never introduce a second accent hue.

**The Ink, Not Hue Rule.** Numbers, labels and legends are set in Night Ink or Slate, never in a chart color. A colored mark beside the figure carries the identity.

**The Chosen Dark Rule.** Dark mode is its own tuned palette, checked against its own surfaces. On the lighter dark-mode blue, primary button text flips to #0d1118.

## Typography

**Sans:** Inter, falling back to ui-sans-serif, system-ui, -apple-system, Segoe UI and Roboto. No web font is loaded. In practice the app renders in the system UI font (Segoe UI on Windows, SF Pro on macOS) unless Inter is installed locally. A mono stack (ui-monospace, Cascadia Code, SF Mono, Menlo) is declared but unused. The typeface is provisional: it waits on the stage's world.

### Hierarchy
- **Display** (600, 3.75rem, line-height 1, tracking -0.025em): the overall score on the results card. The recording timer uses the same treatment at 3rem with tabular numerals.
- **Headline** (600, 1.875rem, line-height 2.25rem, tracking -0.025em): the Home greeting and stat values in History. Debate verdict scores use 2.25rem.
- **Title** (600, 1.5rem, line-height 2rem, tracking -0.025em): page titles in the page header.
- **Heading** (600, 1rem, line-height 1.5rem): card headings such as Coaching tips, Pacing, Filler words and Structure.
- **Body** (400, 0.875rem, line-height 1.25rem): the default for almost all copy, definitions, lists and alerts.
- **Body Reading** (400, 1rem, line-height 2rem): the annotated transcript. The tall leading leaves room for role chips and filler highlights inline.
- **Control** (500, 0.875rem, line-height 1.25rem): buttons, nav items, segmented options and form labels. Control Large (500, 1rem) is used on the record button.
- **Label** (600, 0.75rem, line-height 1rem, tracking 0.025em, uppercase): eyebrows above scores and sections.
- **Caption** (400, 0.6875rem): chart ticks and meter scale labels. Role chips use it at 600, uppercase, tracking 0.025em.

### Named Rules
**The Numbers Speak Rule.** The largest type on any backstage screen is a measured number: the score, the timer or a verdict. It is set semibold and tight, with tabular numerals wherever it updates live.

## Layout

- **Container:** a single centered column, max 72rem (1152px), with 16px side gutters and 32px top and bottom padding under a sticky 56px header.
- **Cards:** content sits in cards on the canvas. Cards are separated by 24px, and have 24px of padding inside.
- **Grids:**
  - The results score card splits into a 14rem score column and a fluid meter column from 768px up.
  - The three detail cards (Pacing, Filler words, Structure) go three across from 1024px up.
- **Breakpoints:** Tailwind defaults: 640px, 768px and 1024px.
- **Spacing:** a 4px base, used mostly at 8, 12, 16 and 24px. Density is compact in text (14px body) and generous in containers (24px card padding).

## Elevation & Depth

The system is flat. Depth comes from three tonal steps: Backstage Gray canvas, Card White surface, Recessed Gray inset. Every container gets a 1px Hairline border. The sticky header is Card White at 90% opacity with an 8px backdrop blur and a bottom hairline.

**Shadow Vocabulary:**
- **Floating tooltip** (`0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)`): used only on the trend-chart tooltip, which floats over the plot.

### Named Rules
**The Backstage No-Shadow Rule.** Cards, buttons and inputs never cast shadows. If something needs to stand out, give it a tonal step or Podium Blue, not elevation.

## Shapes

Radius grows with the size of the element:
- cards: 12px;
- buttons, inputs, alerts, the segmented-control frame and the tooltip: 8px;
- nav items, segmented options and filled role chips: 6px;
- inline transcript marks (role chips, filler highlights): 4px;
- meters, the level bar, the pace marker and the spinner: fully round.

The logo is a Podium Blue tile with an 8/32 corner radius and a white microphone glyph. Borders are always 1px Hairline. Tone-tinted borders appear only on alerts (30% of the tone) and role chips (40–50% of the tone).

### Named Rules
**The Rounder-Is-Bigger Rule.** Never give a small inline element a larger radius than the card that holds it. The scale is 12, 8, 6 and 4px, then full round for anything that measures.

## Components

### Buttons
Quiet until they are the next step.
- **Primary:** Podium Blue fill, white text (#0d1118 in dark mode), Control type, 8px radius, 8px × 16px padding. Hover darkens to Podium Blue Deep. Disabled drops to 50% opacity with a not-allowed cursor.
- **Record (signature):** a primary button at Control Large with 12px × 24px padding. It leads with a 12px glyph: a round dot for "Start speaking", a square for "Stop and get feedback".
- **Secondary:** Card White fill, 1px Hairline border, Night Ink text. Hover fills with Recessed Gray.
- **Ghost:** no fill, Slate text. Hover fills with Recessed Gray and the text turns Night Ink. Used for Discard and Sign out.
- **Focus (all interactive elements):** a 2px Podium Blue outline with a 2px offset.

### Inputs
Card White field with a 1px Hairline border and 8px radius, 8px × 12px padding, Body type, Mist placeholder. On focus the border turns Podium Blue. Labels sit above in Control type.

### Navigation
- **Top bar:** sticky, 56px tall, translucent Card White with blur. It holds the logo and wordmark, then nav items, with the display name and Sign out on the right.
- **Nav items:** Control type, 6px × 12px padding, 6px radius. Inactive items are Slate and get a Recessed Gray fill on hover. The active item is Podium Blue Deep on Podium Tint.
- **Segmented control (Practice input):** an 8px-radius bordered frame with 4px padding, holding options styled like nav items.

### Cards
A Card White container with a 1px Hairline border, 12px radius and 24px padding. Cards are the only container. They never nest visually and never cast shadows.

### Alerts
A tone-soft fill with a 30% tone border, tone-colored text, 8px radius and 8px × 12px padding, in Body type. Tones are bad, warn, good and info, where info uses Podium Tint and Podium Blue Deep. Bad alerts use `role="alert"`; the others use `role="status"`.

### Chips
- **Role chips** label each sentence in the transcript inline. They use Caption at 600, uppercase, with a 1px tone border, 4px radius and 0 × 6px padding. The tones are:
  - thesis and conclusion: Night Ink;
  - claim: Podium Blue Deep;
  - evidence: Good;
  - rebuttal: Warn;
  - everything else: Slate on Hairline.

  Unsupported claims add "· needs evidence" in regular case. Role chips reuse the status hues as an identity code. They are always labelled, so color is never the only signal, but this is a known inconsistency with the status palette to resolve in the restyle.
- **Role summary chips:** Recessed Gray fill, 6px radius, Night Ink text at 0.75rem.

### Signature components
- **Score hero:** a Label eyebrow ("Overall"), a Display numeral, then "out of 100 · band" in Body with the band in Night Ink, and a two-column list of terms (length, words) below. A meter list for pacing, fillers and structure sits in the column beside it.
- **Meters:** a label and figure row (Body or Control, figure in Night Ink, tabular), over an 8px fully round Meter Track with a Chart Blue fill that animates its width over 500ms.
  - **Level meter:** the same, 8px tall. It updates every 75ms and turns Mist when idle.
  - **Pace meter:** a Recessed Gray track with a Meter Track ideal band (130–165 wpm on a 60–220 scale) and a 14px Chart Blue marker with a 2px Card White ring. A plain-language verdict ("Good pace", "A little fast") sits beside the number.
- **Annotated transcript:** Body Reading text with inline role chips and filler words marked in Filler Highlight, 4px radius, with a dotted underline offset 4px. Toggles above it show or hide each layer.
- **Trend chart:**
  - 2px rounded lines in chart-slot order, on 1px Grid lines with an Axis zero line.
  - Each line ends in a 4px marker with a 2px surface ring, labelled at the end with a leader line.
  - Legend chips toggle series.
  - A crosshair shows the floating tooltip.
  - A table view sits underneath.

## Do's and Don'ts

### Do:
- **Do** keep Podium Blue (#2552d0) as the only accent hue: primary actions, the active location, the focus ring, the logo, and labelled marks such as the "Try this" tip icon.
- **Do** build depth with Backstage Gray (#f6f7f9), Card White (#ffffff) and Recessed Gray (#eef0f4), plus 1px Hairline (#dfe3ea) borders.
- **Do** keep every figure in Night Ink (#141a24) or Slate (#5b6474), visible next to its mark, so color never carries a value alone.
- **Do** assign chart series in fixed order (#257de0, #f47230, #00b894, #f2a600), and draw meters as Chart Blue on Meter Track (#cce3fd).
- **Do** pair status colors with an icon and a text label.
- **Do** give every interactive element the 2px Podium Blue focus outline with a 2px offset.
- **Do** set live numbers (timer, scores, table figures) in tabular numerals.
- **Do** keep motion on rehearsal screens functional and subtle: meter fills (500ms), the level meter (75ms), a record pulse or a live waveform. The global reduced-motion override must keep working.

### Don't:
- **Don't** put shadows on cards, buttons or inputs. The trend-chart tooltip is the only shadowed element.
- **Don't** use chart colors for text, or status colors as chart series.
- **Don't** derive dark mode by inverting light values. Use the tuned dark palette, including #0d1118 text on primary buttons.
- **Don't** add decorative motion, gradients or extra hues to Practice, results or the debate room. Nothing may compete with the speaker or the microphone.
- **Don't** restyle the app's Podium Blue and system font to match the landing page. They are the app's own identity; the stage's world is documented separately below.

---

## The Stage: Landing Page

Everything above this line describes backstage. This part records the public landing page as built (`frontend/landing/index.html`, styled by `frontend/src/landing/landing.css`). Its tokens carry a `stage-` prefix in the frontmatter. The practice section shows a real app window: inside that window, backstage tokens and backstage rules apply unchanged.

### Stage Overview

**Creative North Star: "A Stage You Can Test"**

The stage is one cerulean hue at full strength, used as the floor of the page. Giant pale uppercase words sit behind the content like set lettering. White condensed display type stands in front of them. The hero object is a white ruled 3D wave sheet with a soft cast shadow, and it reacts to the visitor's own voice. The page rejects the SaaS hero of headline, screenshot and three feature cards. Its first offer is a mic button and a words-per-minute reading.

The page moves through five grounds from the same ramp, in this order: hero on Cerulean (stage-500), practice on Pale Cerulean (stage-100), Forge on Night (stage-975), engineering on Rinse (stage-50), and the close on Cerulean (stage-500) again. Loud and quiet grounds alternate, and the page ends where it began.

**Key Characteristics:**
- One hue, h232, from #eef9ff to #000e18, plus white. No second hue anywhere outside the app window.
- Width is the hierarchy axis: Archivo at 62% shouts, at 100% it talks.
- Giant background words are set lettering, never text to read.
- Objects that sit on the stage cast soft shadows tinted with Stage Ink. Nothing casts a black or hard-offset shadow.
- Pill buttons in three finishes: white, ink and outline.
- Motion reveals or reports, always on one expo ease-out curve.

### Stage Colors

A single cerulean ramp (OKLCH hue 232), sampled from the reference, plus white.

#### The Ramp
- **Rinse** (stage-50, #eef9ff): the engineering ground; the hover fill of white buttons.
- **Pale Cerulean** (stage-100, #d9f1ff): the practice ground and the phone-docked window ground; chart tracks, code chips and hatching on the engineering ground.
- **Ice** (stage-200, #ace2ff): body text on Night; rules and the latency box border on Rinse.
- **Sky** (stage-300, #7acdf7): small labels and icons on Night, the "no evidence" chip border, the wavy underline under an unsupported claim; secondary chart bars and empty dots on Rinse; the shaded faces of the wave.
- **Haze** (stage-400, #48b3e4): giant background words on Cerulean. Decoration only.
- **Cerulean** (stage-500, #0398cd): the hero and close ground, the page background and the browser theme color.
- **Deep Cerulean** (stage-600, #0679a9): the engineering display heading and figures, the primary chart fill, diagram arrows and the wave's ruled lines.
- **Harbor** (stage-700, #016086): the practice display heading, the focus ring on Rinse and the scrollbar thumb.
- **Depth** (stage-800, #034562): ink-button hover, the Forge card border and rules, the unsupported-claim highlight (at 70%).
- **Abyss** (stage-900, #012d41): giant background words on Night, code chips on Night, the test-set bar.
- **Stage Ink** (stage-950, #001926): all small text on light and mid grounds, the ink button, the outline-button ring, the logo tile, the default focus ring, text selection, the Forge tool card and the model-head blocks. Every stage shadow is tinted with it (rgb 0 25 38).
- **Night** (stage-975, #000e18): the Forge ground.
- **White** (#ffffff): display type on Cerulean and Night, the white button, the wave's top surface, the app window and the pipeline cards.

#### Named Rules
**The One Hue Rule.** Every stage color is a step of the stage ramp, or white. Backstage colors appear only inside the app window, because that window is the app. No second hue, no glass, no colored icon tiles.

**The White Is Big Rule.** White on Cerulean is about 3.3:1, so white type on stage-500 is display size only. Small text is Stage Ink (stage-950) on light and mid grounds, and Ice or Sky (stage-200, stage-300) on Night. Abyss (stage-900) on Cerulean measures 4.39:1 and is never used for text.

**The Giant Behind Rule.** Giant words (Haze on Cerulean, Abyss on Night) are decoration: aria-hidden, unselectable and behind the content. They never sit behind white display type. The hero places its word below the headline on wide screens, and the close anchors "Again" to the bottom so the heading clears it.

### Stage Typography

**Archivo** variable (width axis 62–125, weight axis 100–900), self-hosted as a single Latin woff2 with `font-display: swap`. Fallbacks are Arial Narrow, ui-sans-serif and system-ui. One family does every job; width and weight make the hierarchy.

#### Hierarchy
- **Display** (62% width, weight 860, uppercase, line-height 0.9, tracking -0.005em, balanced): section headings. Hero at clamp(3rem, 1.6rem + 4.6vw, 5.75rem); section heads at clamp(2.75rem, 1.2rem + 4.6vw, 5.5rem); the close at clamp(3rem, 1.4rem + 5vw, 6rem). White on Cerulean and Night, Harbor on Pale Cerulean, Deep Cerulean on Rinse.
- **Giant** (62%, 900, uppercase, line-height 0.78, tracking -0.015em, no wrap): the background words SPEAK, FORGE and Again, at 30–42vw. The hero word is sized by script to fill the space below the headline.
- **Figure** (62%, 880, line-height 0.85, tabular lining numerals): engineering figures at clamp(4rem, 2.6rem + 4.4vw, 6rem); the live pace reading at 2rem.
- **Title** (75%, 760, line-height 1.05, tracking -0.01em): beat titles at clamp(1.75rem, 1.2rem + 1.6vw, 2.5rem), the Forge rebuttal, the demo verdict, the wordmark and the author credit.
- **UI** (87%, 700, uppercase, tracking 0.06em): buttons at 0.9375rem (1rem on large buttons), nav at 0.8125rem, speaker labels and session metadata at 0.75–0.8125rem.
- **Lead** (100%, 500, 1.125rem): the paragraph under each display heading.
- **Body** (100%, 400, 1.0625rem, line-height 1.6): running text, held to a 60ch measure with pretty wrapping.
- **Caption** (100%, 500, 0.875rem): figure captions, the wave caption and chart legends.

#### Named Rules
**The Narrow Shouts Rule.** Width tracks volume: 62% for display, giant and figures, 75% for titles, 87% for UI labels, 100% for anything read at length. Never set running text condensed, and never set a display heading at full width.

### Stage Layout

- **Container:** max 90rem, with 20px side gutters (40px from 768px).
- **Grid:** 12 columns from 1024px, with 32–48px column gaps. Phones get one column.
- **Section rhythm:** 112px top padding (160px from 768px), with matching bottom padding.
- **Hero:** at least the full viewport height (minimum 40rem), in three rows: nav, stage and caption. On wide screens the headline takes 4–5 columns on the left, the wave spans the middle, and the demo panel takes 3 columns on the right. On phones they stack: headline, then the wave with SPEAK, then Try it.
- **Practice:** a sticky app window (7 columns, 78vh tall, 11vh from the top) beside a column of beats, each at least 76vh tall. Inactive beats dim to 35%. On phones the window docks at the top (48svh) on an opaque Pale Cerulean ground.
- **Forge:** a sticky intro (5 columns) beside the transcript and tool call (7 columns).
- **Engineering:** rows divided by 1px Ice rules: figure (4 columns), chart (5 columns), note (3 columns).
- **Breakpoints:** 640px, 768px, 1024px and 1280px.

### Stage Elevation & Depth

Depth comes from three things: the alternating section grounds, the giant words layered behind the content, and soft cast shadows under the few objects that sit on the stage.

**Shadow Vocabulary:**
- **Wave cast shadow** (`radial-gradient(closest-side, rgb(0 25 38 / 0.42), rgb(0 25 38 / 0))`, blurred 14px): an ellipse under the wave. It shifts down, widens and darkens as voice energy rises.
- **Window** (`0 1px 0 0 rgb(0 25 38 / 0.06), 0 30px 60px -30px rgb(0 25 38 / 0.45), 0 0 0 1px rgb(0 25 38 / 0.08)`): the app window in practice. A long, negatively spread drop plus a hairline ring.
- **Pipeline card** (`0 1px 0 rgb(0 25 38 / 0.06), 0 0 0 1px rgb(0 25 38 / 0.1)`): the window's hairline without the drop, for the white step cards on Rinse.
- **White button** (`0 10px 24px -12px rgb(0 25 38 / 0.45)`): lifts the white pill off Cerulean.
- **Outline ring** (`inset 0 0 0 2px #001926`): the outline button's border, drawn as an inset shadow.
- **Record pulse** (`0 0 0 0` to `0 0 0 14px`, white from 55% to 0): the Stop button while the mic is live.

#### Named Rules
**The Cast Shadow Rule.** Only an object that sits on the stage casts a shadow: the wave, the app window, a white button or a white card. Shadows are soft, tinted with Stage Ink (rgb 0 25 38) and never black or hard-offset. Ink buttons and the Forge tool card stay flat.

**The Fade Has a Job Rule.** Stage gradients are functional, never decorative:
- the 1.5rem Pale Cerulean fade under the docked phone window, so beat text slides under it;
- the edge fades on the wave's ridges, so the sheet dissolves rather than ending in a cut;
- the wave's radial cast shadow;
- the 135° Pale Cerulean hatching that marks the unmeasured share of the latency budget.

No gradient fills, washes or gradient text.

### Stage Motion

One curve: expo ease-out (`cubic-bezier(0.16, 1, 0.3, 1)`).
- **Giant letters rise** from 105% below over 1100ms, 70ms apart, once the font has loaded.
- **Word to number:** while the visitor speaks, SPEAK cross-fades (600ms opacity, 800ms move) into their live wpm. Each new digit settles in over 420ms.
- **Wave entrance:** fades and rises from 97% scale over 1400ms, after a 250ms delay. The sheet then runs a demo pattern until Try it, follows the voice while live, and freezes on the result.
- **Pace marker:** slides to the new reading over 700ms.
- **Drift:** giant section words slide from +7% to -7% across their section, driven by scroll (`animation-timeline: view()`).
- **App window:** zooms and pans to each beat's region over 1000ms. Other regions fade to 28% opacity and 30% saturation over 600ms. Filler marks pulse in 160ms apart.
- **Forge rebuttal:** streams in word by word, each fading in over 280ms.
- **Engineering charts:** bars grow from the left over 1200ms; dots grow from 40% over 500ms, 18ms apart, on first view.
- **Buttons:** 200ms color and shadow transitions, plus a 1px press.

#### Named Rules
**The Motion Reports Rule.** Every stage animation either reveals content once or reports something live (the voice, the pace, the active beat). Nothing loops for decoration except the record pulse, which means the mic is on. With reduced motion, the global override cuts durations to 0.01ms, drift is not applied, and the wave holds still until the visitor speaks, without ripples.

### Stage Shapes

- Buttons, the "no evidence" chip, meters, chart bars and dots: fully round.
- The Forge tool card: 16px.
- The app window: 14px.
- Pipeline cards: 12px.
- Model-head blocks: 8px.
- Corpus and latency bars: 6px.
- Code chips and the claim highlight: 4px or less.
- The logo tile keeps backstage's 8/32 radius, in Stage Ink with a white glyph.

Borders are 1px ramp steps (Ice on Rinse, Depth on Night, 20% Stage Ink on Cerulean), except the outline button's 2px ring.

### Stage Components

#### Buttons
Pills in three finishes. All use UI type at 0.9375rem, are 48px tall with 24px side padding and a 10px gap, and press down 1px. Large buttons (Try it, the close CTAs) are 56px tall with 28px padding at 1rem. The nav CTA is 44px tall. Disabled buttons drop to 70% opacity with a progress cursor.
- **White:** white fill, Stage Ink text, the white-button shadow. Hover turns Rinse. Used for the primary action on Cerulean.
- **Ink:** Stage Ink fill, white text, no shadow. Hover turns Depth. Used for the nav CTA and the primary action on Rinse.
- **Line:** transparent, Stage Ink text, 2px inset Stage Ink ring. Hover fills with 10% Stage Ink. Used for secondary links.
- **Icons:** inline SVG with 2px round strokes at 16–20px, set in currentColor.
- **Focus:** 2px outline in the section's ring color (Stage Ink by default, Ice on Night, Harbor on Rinse), 3px offset, 4px radius.

#### Navigation
Logo tile and Title wordmark on the left. UI links at 0.8125rem that underline on hover (hidden below 768px). The ink CTA on the right. It sits on the hero ground with no bar or blur.

#### Signature components
- **Voice wave:** a WebGL2 height field drawn as a tilted white sheet ruled in Deep Cerulean with Sky shading, with a Canvas2D ridge fallback. The cast shadow sits beneath it. A caption below says what the sheet is showing.
- **Demo panel and pace readout:** the white Try it / Stop / Try again button, a status line, then the pace meter. The meter has a 10px track in 15% Stage Ink on a 60–220 wpm scale, a 75% white band for the ideal range (130–165), and a 16px Stage Ink marker with a 3px white ring. The reading is in Figure type beside the label.
- **Giant word:** one Giant-type word per loud section (SPEAK, FORGE, Again). In the hero it becomes the visitor's live wpm.
- **App window:** a 14px white frame with the window shadow, a Card White title bar in backstage type, and the real results screen scaled inside it.
- **Forge transcript:**
  - UI speaker labels in Sky, body text in Ice.
  - The unsupported claim is marked white on 70% Depth with a wavy Sky underline, followed by a "no evidence" pill (Sky border, Ice UI text at 0.6875rem).
  - The tool call sits in a Stage Ink card with a Depth border, 16px radius and 24px padding.
  - The rebuttal streams in as white Title type.
- **Engineering row:** a Deep Cerulean Figure, a Title unit, a chart and a measured note. Charts use Deep Cerulean for the main series, Sky for the comparison and Abyss for the third, with figures in Stage Ink and tabular numerals.
- **Footer:** a 20% Stage Ink rule on Cerulean, the logo and wordmark with the author credit, and plain underlined links.

### Stage Do's and Don'ts

#### Do:
- **Do** take every stage color from the stage ramp (#eef9ff to #000e18) or white.
- **Do** keep the ground order: stage-500, stage-100, stage-975, stage-50, stage-500.
- **Do** set small text in stage-950 (#001926) on light and mid grounds, and in stage-200 (#ace2ff) or stage-300 (#7acdf7) on stage-975.
- **Do** keep white type on stage-500 at display size (3rem and up).
- **Do** set display type in Archivo at 62% width, weight 860–900, uppercase.
- **Do** tint every shadow with Stage Ink (rgb 0 25 38) and keep it soft.
- **Do** run every transition on `cubic-bezier(0.16, 1, 0.3, 1)`, and keep the reduced-motion override and the drift guard working.
- **Do** set the section's `--ring` so the focus outline reads on its ground.

#### Don't:
- **Don't** introduce a second hue, glass, gradient fills or icon tiles on the stage.
- **Don't** use stage-900 (#012d41) for text on stage-500. It measures 4.39:1.
- **Don't** put white display type over a giant background word, or give giant words meaning a reader needs.
- **Don't** use black or hard-offset shadows, or shadow the ink button or the Forge card.
- **Don't** set running text condensed, or headings at full width.
- **Don't** use gradients except as a working fade, the wave's shadow or the unmeasured hatch.
- **Don't** bring backstage's Podium Blue or Inter onto the stage outside the app window.
