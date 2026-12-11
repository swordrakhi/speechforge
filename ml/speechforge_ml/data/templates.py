"""Template and slot banks for the non-argument parts of a speech.

Real IBM arguments supply the claims. These banks supply what surrounds them:
greetings, theses, signposts, evidence, reasoning, rebuttals and conclusions.
Every 5th template of each bank (index % 5 == 4) is held out of the
train/val splits and appears only in test, so the test metrics show whether
the model generalises beyond the phrasings it trained on.
"""

from __future__ import annotations

import random
import string
from dataclasses import dataclass

HOLDOUT_MOD = 5


@dataclass(frozen=True)
class Bank:
    name: str
    items: tuple[str, ...]

    def pick(self, rng: random.Random, split: str) -> str:
        if split == "test":
            return rng.choice(self.items)
        pool = [t for i, t in enumerate(self.items) if i % HOLDOUT_MOD != HOLDOUT_MOD - 1]
        return rng.choice(pool or list(self.items))


def _bank(name: str, *items: str) -> Bank:
    return Bank(name, tuple(items))


GREETING = _bank(
    "greeting",
    "Good morning, everyone.",
    "Good evening, ladies and gentlemen.",
    "Thank you all for being here today.",
    "Hello everyone, and thanks for having me.",
    "Thank you, madam chair.",
    "Good afternoon to the judges and my fellow speakers.",
    "It is an honor to speak to you today.",
    "Thanks for the introduction.",
    "Hi everyone, my name is {name}.",
    "Good morning, and thank you for the opportunity to speak.",
    "Hello, my name is {name}, and I am glad to be here.",
    "Good evening, honorable judges and members of the audience.",
    "Thank you for coming out tonight.",
    "Hi, I'm {name}.",
    "Welcome, everyone.",
)

HOOK = _bank(
    "hook",
    "Imagine waking up tomorrow in a very different world.",
    "Let me start with a question.",
    "Picture a typical family in your neighborhood.",
    "Think about the last time you had to make a difficult choice.",
    "A few years ago, I would have disagreed with everything I am about to say.",
    "Every single day, millions of people live with the results of this decision.",
    "Here is a story that changed how I see this issue.",
    "Close your eyes for a second and imagine you are seventeen again.",
    "Not long ago, a friend of mine asked me a simple question.",
    "This is a debate about who we want to be as a society.",
)

THESIS = _bank(
    "thesis",
    "Today I want to argue that {stance_claim}.",
    "My position is simple: {stance_claim}.",
    "I am here to argue {side} the motion that {motion}.",
    "In this speech, I will show you why {stance_claim}.",
    "The question before us is whether {motion}, and my answer is {yes_no}.",
    "Let me be clear from the start: {stance_claim}.",
    "I firmly believe that {stance_claim}.",
    "My argument today is that {stance_claim}.",
    "I stand {side} the motion that {motion}.",
    "Over the next few minutes, I will make the case that {stance_claim}.",
    "The core of my case is this: {stance_claim}.",
    "I will convince you that {stance_claim}.",
    "Here is what I believe: {stance_claim}.",
    "My thesis is straightforward: {stance_claim}.",
    "I rise to speak {side} the motion that {motion}.",
    "Simply put, {stance_claim}.",
    "Tonight, I will defend one idea: {stance_claim}.",
    "Everything I say today supports one conclusion: {stance_claim}.",
    "I want to persuade you that {stance_claim}.",
    "The case I am making is that {stance_claim}.",
)

FIRST_PREFIX = _bank(
    "first_prefix",
    "First, ",
    "First of all, ",
    "To begin with, ",
    "My first point is that ",
    "Let me start with this: ",
    "The first reason is that ",
    "To start, ",
    "Firstly, ",
    "My opening argument is that ",
    "Let's begin here: ",
)

MIDDLE_PREFIX = _bank(
    "middle_prefix",
    "Second, ",
    "Another important point is that ",
    "Furthermore, ",
    "In addition, ",
    "On top of that, ",
    "Moreover, ",
    "Next, ",
    "Beyond that, ",
    "Equally important, ",
    "Consider also that ",
    "Additionally, ",
    "My next point is that ",
    "What is more, ",
    "Another reason is that ",
    "Secondly, ",
)

LAST_PREFIX = _bank(
    "last_prefix",
    "Finally, ",
    "My final point is that ",
    "Most importantly, ",
    "Last but not least, ",
    "Lastly, ",
    "The last reason is that ",
    "Above all, ",
    "And finally, ",
    "One last point: ",
    "Perhaps most importantly, ",
)

TRANSITION = _bank(
    "transition",
    "Let me move on to my next point.",
    "That brings me to my second argument.",
    "Now, let us look at this from another angle.",
    "Building on that idea, there is more to consider.",
    "With that in mind, let me turn to the next issue.",
    "But that is not the only reason.",
    "Let me now shift gears.",
    "Now let me turn to the evidence.",
    "There is a second reason that matters even more.",
    "Let us take a step back for a moment.",
    "Here is where it gets interesting.",
    "This leads directly to my next point.",
    "Now consider the other side of the coin.",
    "Let me give you one more reason.",
    "Moving on.",
    "Next, let me address something important.",
    "That was the first half of my case.",
    "With that established, let us continue.",
    "Let me now explain why this matters.",
    "I would like to make one more thing clear.",
)

EVIDENCE = _bank(
    "evidence",
    "According to a {year} study by {org}, {pct} percent of {group} {finding}.",
    "For example, in {place}, {group} {finding} after a similar change.",
    "Research from {org} shows that {group} {finding}.",
    "Data published by {org} in {year} found that {group} were {mult} times more likely to {outcome}.",
    "A survey of {num} {group} found that {pct} percent {finding}.",
    "Consider {place}, where {group} {finding} within {years} years.",
    "Statistics from {org} show a {pct} percent change among {group}.",
    "In one well-known case in {place}, {group} {finding}.",
    "Experts at {org} estimate that {num} {group} are affected every year.",
    "Look at the numbers: {pct} percent of {group} {finding}.",
    "A {year} report from {org} concluded that {group} {finding}.",
    "Historically, when {place} tried something similar, {group} {finding}.",
    "Studies by {org} consistently show that {group} {finding}.",
    "When {place} tried this in {year}, {pct} percent of {group} {finding}.",
    "A review of {num} studies found that {group} {finding}.",
    "For instance, {group} in {place} {finding}.",
    "Evidence from {org} indicates that {group} {finding}.",
    "In {year}, {org} documented that {group} {finding}.",
    "Polling by {org} found that {pct} percent of {group} agree.",
    "Just look at {place}, where {group} {finding}.",
    "Countries like {place} have already moved in this direction, and {group} {finding}.",
    "Take {place} as an example: {group} {finding}.",
    "The figures from {org} are striking: {pct} percent of {group} {finding}.",
    "One {year} analysis by {org} showed that {group} {finding}.",
    "A long-term study in {place} tracked {num} {group} and found they {finding}.",
)

REASONING = _bank(
    "reasoning",
    "This matters because {consequence}.",
    "The reason is simple: {consequence}.",
    "If we ignore this, {consequence}.",
    "In other words, {consequence}.",
    "That is important, because {consequence}.",
    "This shows that {consequence}.",
    "The logic here is clear: {consequence}.",
    "What this means is that {consequence}.",
    "And when that happens, {consequence}.",
    "Think about what follows: {consequence}.",
    "Put simply, {consequence}.",
    "This is exactly why {consequence}.",
    "The implication is that {consequence}.",
    "It follows that {consequence}.",
    "Because of this, {consequence}.",
    "That tells us something important: {consequence}.",
    "We should act now so that {group} are protected.",
    "People like you and me end up paying for this.",
    "This is a basic question of fairness, and fairness is not optional.",
    "It is actually more expensive in the long run to do nothing.",
    "We need the kind of policy that works for everyone, not just a few.",
    "So the real question is who pays the price.",
    "That is exactly right, and the data backs it up.",
    "You know the saying: prevention is better than cure, and it applies here.",
    "I mean this quite literally: {consequence}.",
)

CONSEQUENCE = _bank(
    "consequence",
    "the people who need help the most will be left behind",
    "{ref} protects the rights of ordinary people",
    "{ref} creates real costs that society cannot ignore",
    "we end up punishing those who have done nothing wrong",
    "individual freedom has to be weighed against public safety",
    "the benefits clearly outweigh the risks",
    "the risks clearly outweigh the benefits",
    "trust between citizens and the state is at stake",
    "long-term harm is far more expensive than prevention",
    "fairness requires us to treat everyone equally",
    "the current system is failing the very people it should protect",
    "a small change here can have a huge impact",
    "the burden falls on {group}",
    "we cannot claim to value freedom while ignoring this",
    "doing nothing is also a choice with consequences",
    "{group} deserve a system that works for them",
    "the market alone will not fix this problem",
    "good intentions are not enough without good results",
    "this is ultimately a question of human dignity",
    "the evidence points in only one direction",
    "every year we wait, the problem gets worse",
    "we would be setting a dangerous precedent",
    "the status quo is simply not sustainable",
    "our values should guide our laws",
    "{group} would pay the highest price",
)

REBUTTAL_SETUP = _bank(
    "rebuttal_setup",
    "Some people argue that {opp}.",
    "My opponents will tell you that {opp}.",
    "Now, critics claim that {opp}.",
    "You might hear that {opp}.",
    "The other side says that {opp}.",
    "It is often said that {opp}.",
    "One common objection is that {opp}.",
    "Some will say that {opp}.",
    "I know what the opposition will argue: {opp}.",
    "A frequent counterargument is that {opp}.",
)

REBUTTAL_RESPONSE = _bank(
    "rebuttal_response",
    "But {counter}.",
    "However, {counter}.",
    "That argument falls apart because {counter}.",
    "The problem with that view is that {counter}.",
    "But that simply is not true, because {counter}.",
    "Yet {counter}.",
    "That sounds reasonable, but {counter}.",
    "I disagree, because {counter}.",
    "This misses the point, because {counter}.",
    "The trouble is that {counter}.",
)

REBUTTAL_ONE_LINE = _bank(
    "rebuttal_one_line",
    "Some say that {opp}, but {counter}.",
    "Critics claim that {opp}, yet {counter}.",
    "The opposition may argue that {opp}; however, {counter}.",
    "Yes, some believe that {opp}, but {counter}.",
    "It is tempting to think that {opp}, but {counter}.",
)

COUNTER = _bank(
    "counter",
    "it ignores the people who are hurt the most",
    "the evidence simply does not support it",
    "it confuses a rare exception with the general rule",
    "the costs of doing nothing are far higher",
    "it assumes the current system works, and it does not",
    "it overlooks the long-term consequences",
    "it focuses on intentions instead of results",
    "the same logic would justify almost anything",
    "it rests on a false choice",
    "real-world experience shows the opposite",
    "it treats a symptom instead of the cause",
    "it underestimates how much is at stake",
)

CONCLUSION = _bank(
    "conclusion",
    "In conclusion, {stance_claim}.",
    "To sum up, {stance_claim}.",
    "For all of these reasons, I urge you to {support} the motion.",
    "So let me leave you with this: {stance_claim}.",
    "In the end, the choice is clear: {stance_claim}.",
    "That is why {stance_claim}.",
    "To conclude, the evidence and the principles both lead to one place: {stance_claim}.",
    "Ultimately, {stance_claim}.",
    "So I ask you to stand with me and {support} the motion.",
    "Let me finish where I started: {stance_claim}.",
    "Taking everything together, {stance_claim}.",
    "I hope I have convinced you that {stance_claim}.",
    "In closing, remember that {stance_claim}.",
    "The conclusion is unavoidable: {stance_claim}.",
    "Thank you, and I urge you to {support} this motion.",
    "To wrap up, {stance_claim}.",
)

CLOSING = _bank(
    "closing",
    "Thank you.",
    "Thank you for listening.",
    "Thanks so much for your time.",
    "I look forward to your questions.",
    "Thank you very much.",
)

ASIDE = _bank(
    "aside",
    "I actually had a long day yesterday, so bear with me.",
    "By the way, I like the room we are in today.",
    "I almost forgot my notes this morning.",
    "My grandmother used to love telling stories like this one.",
    "Sorry, let me check my notes.",
    "Can everyone hear me okay?",
    "I was thinking about this on the bus, right before I came here.",
    "Bear with me for a second.",
    "Sorry, I lost my place for a moment.",
    "Anyway, the weather has been great this week.",
    "I should have brought some water up here.",
    "Is the microphone working at the back?",
)

SLOTS: dict[str, tuple[str, ...]] = {
    "org": (
        "the World Health Organization", "Harvard University", "the OECD", "researchers at Stanford",
        "the Pew Research Center", "the Bureau of Labor Statistics", "UNESCO",
        "the National Bureau of Economic Research", "the Brookings Institution", "Oxford University",
        "the RAND Corporation", "the United Nations", "the World Bank",
        "the American Psychological Association", "the Centers for Disease Control", "MIT economists",
        "the Gallup organization", "the European Commission", "Amnesty International",
        "the Institute for Fiscal Studies", "Yale researchers", "the International Monetary Fund",
        "the National Academy of Sciences", "the London School of Economics", "Human Rights Watch",
    ),
    "group": (
        "students", "families", "small business owners", "teenagers", "workers", "patients", "voters",
        "local communities", "low-income households", "young adults", "parents", "teachers", "taxpayers",
        "older citizens", "children", "consumers", "employers", "doctors", "rural residents",
        "new immigrants",
    ),
    "finding": (
        "reported significantly better outcomes", "experienced measurable harm", "saw their costs rise sharply",
        "were more likely to succeed", "reported lower levels of stress", "faced serious long-term consequences",
        "saw no meaningful benefit", "became more financially secure", "were less likely to be treated fairly",
        "showed clear improvements in wellbeing", "lost trust in public institutions", "reported feeling safer",
        "struggled to adapt", "benefited the most", "were disproportionately affected",
        "saw their opportunities expand", "reported higher satisfaction", "faced new barriers",
        "changed their behavior almost immediately", "paid the highest price",
    ),
    "outcome": (
        "drop out", "report harm", "find stable work", "recover fully", "face discrimination",
        "struggle financially", "succeed long term", "change their minds", "feel excluded", "be better informed",
    ),
    "place": (
        "Sweden", "Canada", "Japan", "Germany", "Brazil", "New Zealand", "South Korea", "the Netherlands",
        "Australia", "Kenya", "Norway", "Chile", "India", "Portugal", "Singapore", "Texas", "California",
        "Scotland", "Finland", "Mexico",
    ),
    "mult": ("two", "three", "four", "five", "1.5", "2.5"),
    "num": ("500", "2,000", "10,000", "thousands of", "over a million", "hundreds of", "40,000", "1,200"),
    "ref": ("this policy", "this proposal", "the motion", "this change", "this approach"),
    "name": ("Alex", "Priya", "Jordan", "Sam", "Maria", "Daniel", "Aisha", "Kevin", "Lena", "Omar", "Chris", "Mei"),
}


def fill(template: str, rng: random.Random, ctx: dict[str, str], split: str, capitalize: bool = True) -> str:
    """Fill every {slot} of a template. Context keys win over random slot banks."""
    values: dict[str, str] = {}
    for _, field_name, _, _ in string.Formatter().parse(template):
        if not field_name or field_name in values:
            continue
        if field_name in ctx:
            values[field_name] = ctx[field_name]
        elif field_name == "year":
            values[field_name] = str(rng.randint(1995, 2025))
        elif field_name == "pct":
            values[field_name] = str(rng.randint(5, 95))
        elif field_name == "years":
            values[field_name] = rng.choice(["two", "three", "five", "ten"])
        elif field_name == "consequence":
            values[field_name] = fill(CONSEQUENCE.pick(rng, split), rng, ctx, split, capitalize=False)
        elif field_name == "counter":
            values[field_name] = fill(COUNTER.pick(rng, split), rng, ctx, split, capitalize=False)
        elif field_name in SLOTS:
            values[field_name] = rng.choice(SLOTS[field_name])
        else:
            raise KeyError(f"unknown template slot {field_name!r} in {template!r}")
    out = template.format(**values)
    return out[0].upper() + out[1:] if out and capitalize else out
