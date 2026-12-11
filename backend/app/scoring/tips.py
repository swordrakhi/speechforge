"""Actionable coaching tips, ordered by the biggest problems first."""

from __future__ import annotations

from speechforge_ml.features import IDEAL_WPM

from ..schemas import FillersOut, PacingOut, StructureOut, Tip

MAX_TIPS = 5


def _quote(text: str, limit: int = 90) -> str:
    return f'"{text}"' if len(text) <= limit else f'"{text[: limit - 1].rstrip()}…"'


def build_tips(pacing: PacingOut, fillers: FillersOut, structure: StructureOut, n_words: int,
               min_words_for_structure: int) -> list[Tip]:
    warn: list[Tip] = []
    info: list[Tip] = []
    praise: list[Tip] = []
    lo, hi = IDEAL_WPM

    if n_words == 0:
        return [Tip(area="overall", severity="warn", message="We didn't catch any words. Check your microphone and try again.")]

    # ---- pacing
    if pacing.verdict == "too_fast":
        warn.append(Tip(area="pacing", severity="warn", message=(
            f"You averaged {pacing.wpm:.0f} words per minute. Aim for {lo:.0f}-{hi:.0f}: "
            "pause for a breath at the end of every sentence and let your key points land.")))
    elif pacing.verdict == "too_slow":
        warn.append(Tip(area="pacing", severity="warn", message=(
            f"You averaged {pacing.wpm:.0f} words per minute, slower than the {lo:.0f}-{hi:.0f} sweet spot. "
            "Rehearse your transitions so you don't search for words mid-sentence.")))
    if pacing.long_pauses >= 2:
        info.append(Tip(area="pacing", severity="info", message=(
            f"{pacing.long_pauses} pauses ran longer than 2 seconds. Short, deliberate pauses help, "
            "but long ones sound like you've lost your place. Keep a one-line outline handy.")))
    if pacing.speech_ratio > 0.93 and pacing.verdict != "too_slow":
        info.append(Tip(area="pacing", severity="info", message=(
            "You barely paused. Pausing for a beat after an important claim gives the audience time to absorb it.")))
    if pacing.estimated:
        info.append(Tip(area="pacing", severity="info", message=(
            "Pacing is estimated from the transcript alone. Record with your microphone for timing-based feedback.")))
    if pacing.score >= 85 and pacing.verdict == "good":
        praise.append(Tip(area="pacing", severity="praise", message=f"Great pace: {pacing.wpm:.0f} WPM with natural pauses."))

    # ---- fillers
    if fillers.count and fillers.per_minute >= 3:
        top_word, top_n = next(iter(fillers.by_word.items()))
        warn.append(Tip(area="fillers", severity="warn", message=(
            f"You used {fillers.count} filler words ({fillers.per_minute:.1f} per minute). "
            f'Your most common was "{top_word}" ({top_n}x). Try replacing fillers with a silent pause.')))
    elif fillers.count and fillers.per_minute >= 1.5:
        top_word = next(iter(fillers.by_word))
        info.append(Tip(area="fillers", severity="info", message=(
            f'A few fillers slipped in ({fillers.count}), mostly "{top_word}". Notice where they cluster, '
            "usually at the start of a new point.")))
    if fillers.by_kind.get("repetition", 0) + fillers.by_kind.get("false_start", 0) >= 3:
        info.append(Tip(area="fillers", severity="info", message=(
            "Several restarts and repeated words. Slow down slightly before each new idea so you can "
            "plan the sentence before you start it.")))
    if fillers.per_minute < 1.0:
        praise.append(Tip(area="fillers", severity="praise", message="Clean delivery, with almost no filler words."))

    # ---- structure
    if n_words < min_words_for_structure:
        info.append(Tip(area="structure", severity="info", message=(
            "Speak for at least 30 seconds to get a reliable argument-structure score.")))
    else:
        if "thesis" in structure.missing:
            warn.append(Tip(area="structure", severity="warn", message=(
                "We couldn't find a clear thesis. State your position in your first two sentences, "
                'e.g. "Today I\'ll argue that ...".')))
        if structure.unsupported_claims:
            claim = structure.unsupported_claims[0]
            warn.append(Tip(area="structure", severity="warn", message=(
                f"{len(structure.unsupported_claims)} claim(s) had no supporting evidence, such as {_quote(claim)} "
                "Follow each claim with an example, statistic or source.")))
        if "conclusion" in structure.missing:
            info.append(Tip(area="structure", severity="info", message=(
                'End with a conclusion that restates your thesis ("For these reasons, ..."). '
                "Audiences remember endings best.")))
        if structure.roles.get("transition", 0) == 0 and structure.roles.get("claim", 0) >= 2:
            info.append(Tip(area="structure", severity="info", message=(
                'Signpost your points ("First...", "My second reason...") so listeners can follow your structure.')))
        if structure.score >= 80:
            praise.append(Tip(area="structure", severity="praise", message=(
                "Well-organised argument: a clear thesis, supported claims and a strong close.")))

    tips = warn + info + praise
    return tips[:MAX_TIPS] if tips else [Tip(area="overall", severity="praise", message="Solid speech. Keep practising!")]
