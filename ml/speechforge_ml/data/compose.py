"""Assemble labelled speeches from real arguments plus template scaffolding.

Each speech is a list of units (sentence text plus rhetorical role). A latent
quality q in [0, 1] controls how well organised the speech is. Lower q makes
it more likely that the thesis or conclusion is missing, that claims have no
evidence, that the order is shuffled, that the stance contradicts itself, or
that off-topic material appears. A transparent rubric
(:func:`structure_rubric`) turns the resulting structure into a 0-100 label.
That rubric also uses IBM's human quality ratings of the claims involved.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from ..text import split_sentences
from . import templates as T
from .ibm import Argument, Topic


@dataclass(slots=True)
class Unit:
    text: str
    role: str
    signposted: bool = False


@dataclass(slots=True)
class Composition:
    motion: str
    stance: int
    units: list[Unit]
    components: dict = field(default_factory=dict)
    structure: float = 0.0


def lower_first(text: str) -> str:
    first = text.split(" ", 1)[0]
    if first == "I" or first.startswith("I'") or (len(first) > 1 and first.isupper()):
        return text
    return text[0].lower() + text[1:]


def stance_clause(motion: str, stance: int) -> str:
    """'We should ban whaling' -> 'we should (not) ban whaling'."""
    m = lower_first(motion)
    if stance > 0:
        return m
    for pro, con in (
        ("brings more harm than good", "brings more good than harm"),
        ("bring more harm than good", "bring more good than harm"),
    ):
        if pro in m:
            return m.replace(pro, con)
    if " should " in m:
        return m.replace(" should ", " should not ", 1)
    return f"it is wrong to say that {m}"


def argument_units(arg: Argument, role: str, prefix: str | None = None) -> list[Unit]:
    """Split a (possibly multi-sentence) argument into units. The first
    sentence carries the role, follow-up sentences count as reasoning."""
    sents = [s.text for s in split_sentences(arg.text)] or [arg.text]
    units = []
    for i, sent in enumerate(sents):
        sent = sent[0].upper() + sent[1:]
        if i == 0 and prefix:
            sent = prefix + lower_first(sent)
        units.append(Unit(sent, role if i == 0 else "reasoning", signposted=bool(i == 0 and prefix)))
    return units


_MODAL = ("should", "must", "ought", "need to", "needs to", "have to", "has to")


def is_descriptive(text: str) -> bool:
    """True for arguments that state something about the world rather than what
    ought to happen, so they read sensibly after 'a study found that ...'."""
    low = f" {text.lower()} "
    return not any(f" {m} " in low for m in _MODAL)


def _strip_end(text: str) -> str:
    """First sentence of an argument, lower-cased and without final punctuation,
    ready to be embedded in a template ("Some say that {opp}, but ...")."""
    sents = split_sentences(text)
    first = sents[0].text if sents else text
    return lower_first(first).rstrip(" .!?")


class SpeechComposer:
    def __init__(self, topics: dict[str, Topic], split: str, seed: int = 0):
        if not topics:
            raise ValueError("no topics to compose speeches from")
        self.topics = list(topics.values())
        self.split = split
        self.rng = random.Random(seed)

    # ------------------------------------------------------------------ helpers
    def _tpl(self, bank: T.Bank, ctx: dict[str, str]) -> str:
        return T.fill(bank.pick(self.rng, self.split), self.rng, ctx, self.split)

    def _nat(self, bank: T.Bank, ctx: dict[str, str], pool: list[Argument]) -> str:
        """Fill a *_NATURAL template, drawing fresh real-argument text for {own}."""
        rng = self.rng
        arg = rng.choice(pool)
        desc = [a for a in pool if is_descriptive(a.text)]
        return self._tpl(bank, {**ctx, "own": _strip_end(arg.text),
                                "own_desc": _strip_end(rng.choice(desc or pool).text)})

    def _conclusion(self, ctx: dict[str, str], pool: list[Argument]) -> str:
        rng = self.rng
        r = rng.random()
        if r < 0.3:
            return self._tpl(T.CONCLUSION, ctx)
        if r < 0.45:
            return self._nat(T.CONCLUSION_CASUAL, ctx, pool)
        signpost = T.CONCLUSION_SIGNPOST.pick(rng, self.split)
        body = self._nat(T.CONCLUSION_BODY, ctx, pool)
        text = signpost + (lower_first(body) if signpost else body)
        return text[0].upper() + text[1:] + "."

    def _off_topic_argument(self, topic: Topic) -> Argument:
        other = self.rng.choice([t for t in self.topics if t is not topic] or self.topics)
        return self.rng.choice(other.pro + other.con)

    # ---------------------------------------------------------------- compose
    def compose(self) -> Composition:
        rng = self.rng
        topic = rng.choice(self.topics)
        stance = rng.choice((1, -1))
        q = rng.random()  # latent organisation quality
        p_drop = 0.65 * (1.0 - q)
        ctx = {
            "stance_claim": stance_clause(topic.motion, stance),
            "motion": lower_first(topic.motion),
            "side": "for" if stance > 0 else "against",
            "support": "support" if stance > 0 else "oppose",
            "yes_no": "yes" if stance > 0 else "no",
        }
        own, opp = topic.side(stance), topic.side(-stance)
        n_claims = min(len(own), rng.choice((1, 2, 2, 3, 3, 3, 4, 4, 5)))
        claims = rng.sample(own, n_claims)
        # real text to embed in evidence, reasoning, rebuttals and conclusions
        pool = [a for a in own if a not in claims] or own

        units: list[Unit] = []
        if rng.random() < 0.5:
            units.append(Unit(self._tpl(T.GREETING, ctx), "other"))
        if rng.random() < 0.3:
            hook = self._tpl(T.HOOK, ctx) if rng.random() < 0.5 else self._nat(T.HOOK_NATURAL, ctx, pool)
            units.append(Unit(hook, "other"))
        if rng.random() > p_drop * 0.9:
            thesis = self._tpl(T.THESIS, ctx) if rng.random() < 0.5 else self._nat(T.THESIS_NATURAL, ctx, pool)
            units.append(Unit(thesis, "thesis"))

        use_signposts = rng.random() < 0.3 + 0.6 * q
        contradiction_slot = rng.randrange(n_claims) if rng.random() < 0.22 * (1 - q) and opp else -1
        for i, arg in enumerate(claims):
            if i == contradiction_slot:
                arg = rng.choice(opp)  # argues the *other* side without framing it as a rebuttal
            if i > 0 and use_signposts and rng.random() < 0.35:
                units.append(Unit(self._tpl(T.TRANSITION, ctx), "transition"))
            prefix = None
            if use_signposts and rng.random() < 0.7:
                bank = T.FIRST_PREFIX if i == 0 else (T.LAST_PREFIX if i == n_claims - 1 else T.MIDDLE_PREFIX)
                if i > 0 and rng.random() < 0.25:
                    bank = T.CASUAL_PREFIX
                prefix = bank.pick(rng, self.split)
            elif i > 0 and rng.random() < 0.15:
                prefix = T.CASUAL_PREFIX.pick(rng, self.split)
            if i != contradiction_slot and rng.random() < 0.12:
                # a short, plain claim: templated wording must not mean "not a claim"
                short = T.CLAIM_SHORT_PRO if stance > 0 else T.CLAIM_SHORT_CON
                text = self._tpl(short, ctx)
                if prefix:
                    text = prefix + lower_first(text)
                units.append(Unit(text, "claim", signposted=bool(prefix)))
            else:
                units.extend(argument_units(arg, "claim", prefix))
            if rng.random() > p_drop:
                evidence = (self._tpl(T.EVIDENCE, ctx) if rng.random() < 0.4
                            else self._nat(T.EVIDENCE_NATURAL, ctx, pool))
                units.append(Unit(evidence, "evidence"))
            if rng.random() < 0.3 + 0.3 * q:
                reasoning = (self._tpl(T.REASONING, ctx) if rng.random() < 0.4
                             else self._nat(T.REASONING_NATURAL, ctx, pool))
                units.append(Unit(reasoning, "reasoning"))

        if opp and rng.random() < 0.2 + 0.4 * q:
            opp_arg = rng.choice(opp)
            rctx = {**ctx, "opp": _strip_end(opp_arg.text)}
            if rng.random() < 0.65:
                if rng.random() < 0.4:
                    units.append(Unit(self._nat(T.REBUTTAL_ONE_LINE_NATURAL, rctx, pool), "rebuttal"))
                else:
                    units.append(Unit(self._nat(T.REBUTTAL_SETUP_NATURAL, rctx, pool), "rebuttal"))
                    units.append(Unit(self._nat(T.REBUTTAL_RESPONSE_NATURAL, rctx, pool), "rebuttal"))
            elif rng.random() < 0.4:
                units.append(Unit(self._tpl(T.REBUTTAL_ONE_LINE, rctx), "rebuttal"))
            else:
                units.append(Unit(self._tpl(T.REBUTTAL_SETUP, rctx), "rebuttal"))
                if rng.random() < 0.3:  # answer the objection with one of our own arguments
                    rctx["counter"] = _strip_end(rng.choice(own).text)
                units.append(Unit(self._tpl(T.REBUTTAL_RESPONSE, rctx), "rebuttal"))

        n_off_topic = 0
        if rng.random() < 0.2 * (1 - q):
            off = self._off_topic_argument(topic)
            pos = rng.randint(1, max(1, len(units)))
            units[pos:pos] = [Unit(u.text, "other") for u in argument_units(off, "other")]
            n_off_topic = 1
        n_asides = 0
        if rng.random() < 0.15 * (1 - q) + 0.03:
            units.insert(rng.randint(0, len(units)), Unit(self._tpl(T.ASIDE, ctx), "other"))
            n_asides = 1

        if rng.random() > p_drop * 0.9:
            units.append(Unit(self._conclusion(ctx, pool), "conclusion"))
        if rng.random() < 0.45:
            units.append(Unit(self._tpl(T.CLOSING, ctx), "other"))

        shuffled = False
        if len(units) > 4 and rng.random() < 0.25 * (1 - q):
            middle = units[1:-1]
            rng.shuffle(middle)
            units = [units[0], *middle, units[-1]]
            shuffled = True

        own_claims = [c for i, c in enumerate(claims) if i != contradiction_slot]
        components = {
            "quality_latent": round(q, 4),
            "n_claims": n_claims,
            "contradictions": int(contradiction_slot >= 0),
            "off_topic": n_off_topic,
            "asides": n_asides,
            "shuffled": shuffled,
            "mean_claim_quality": round(sum(a.quality for a in own_claims) / max(1, len(own_claims)), 4),
        }
        comp = Composition(topic.motion, stance, units, components)
        comp.structure = structure_rubric(comp, noise=rng.gauss(0.0, 2.5))
        return comp


def structure_rubric(comp: Composition, noise: float = 0.0) -> float:
    """Score argument organisation 0-100 from the composed units.

    Points: thesis (14, plus 6 if early), up to 3 own claims (8 each), evidence
    directly supporting claims (18), a conclusion at the end (12, or 5 if
    elsewhere), signposting (up to 9), rebuttal (6), and IBM claim quality (10).
    Penalties: off-topic material, self-contradiction, scrambled order, asides.
    """
    roles = [u.role for u in comp.units]
    content = [i for i, r in enumerate(roles) if r != "other"]
    c = comp.components
    score = 0.0

    if "thesis" in roles:
        score += 14
        first_content = [roles[i] for i in content[:2]]
        if "thesis" in first_content:
            score += 6

    own_claims = max(0, c["n_claims"] - c["contradictions"])
    score += 8 * min(own_claims, 3)

    claim_idx = [i for i, r in enumerate(roles) if r == "claim"]
    supported = 0
    for i in claim_idx:
        j = i + 1
        while j < len(roles) and roles[j] == "reasoning":  # skip the claim's own elaboration
            j += 1
        if j < len(roles) and roles[j] == "evidence":
            supported += 1
    if claim_idx:
        score += 18 * supported / len(claim_idx)

    if "conclusion" in roles:
        score += 12 if content and roles[content[-1]] == "conclusion" else 5

    signposts = roles.count("transition") + sum(1 for u in comp.units if u.signposted)
    score += 3 * min(signposts, 3)
    if "rebuttal" in roles:
        score += 6
    score += 10 * min(1.0, max(0.0, (c["mean_claim_quality"] - 0.45) / 0.5))

    score -= 8 * c["off_topic"] + 10 * c["contradictions"] + 3 * c["asides"]
    if c["shuffled"]:
        score -= 10
    return round(min(100.0, max(0.0, score + noise)), 2)
