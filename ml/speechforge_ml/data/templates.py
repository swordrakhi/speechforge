"""Template and slot banks for the non-argument parts of a speech.

Real IBM arguments supply the claims. These banks supply what surrounds them:
greetings, theses, signposts, evidence, reasoning, rebuttals and conclusions.
Every 5th template of each bank (index % 5 == 4) is held out of the
train/val splits and appears only in test, so the test metrics show whether
the model generalises beyond the phrasings it trained on.

The *_NATURAL banks wrap real argument text ({own}, {opp}) in role framing, so
that natural-sounding wording is not a giveaway for "claim": a model trained
only on closed templates learns to call every natural sentence a claim.
Numbers are written as digits or words, and quantities are sometimes vague,
because transcripts of speech rarely contain "14%".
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

THESIS_NATURAL = _bank(
    "thesis_natural",
    "I think {stance_claim}.",
    "So, I believe {stance_claim}.",
    "I'm going to argue that {stance_claim}.",
    "My position is that {own}.",
    "I want to make the case that {stance_claim}.",
    "Let me explain why {stance_claim}.",
    "We believe that {stance_claim}.",
    "Our side believes that {stance_claim}.",
    "I am {side} the motion, because {own}.",
    "Today's question is whether {motion}, and I say {yes_no}.",
    "Honestly, I think {stance_claim}.",
    "We are here to {support} the motion that {motion}.",
    "The answer to today's question is simple: {stance_claim}.",
    "I'm here to tell you why {stance_claim}.",
    "I strongly believe that {stance_claim}, and here is why.",
    "We on this side believe that {stance_claim}.",
    "My view is clear: {stance_claim}.",
    "I want to explain why I think {stance_claim}.",
    "Let me tell you why {stance_claim}.",
    "Our case is that {stance_claim}.",
)

CASUAL_PREFIX = _bank(
    "casual_prefix",
    "Also, ",
    "And ",
    "Plus, ",
    "The main thing is that ",
    "Another thing is that ",
    "The biggest problem is that ",
    "Not only that, but ",
    "Here's the thing: ",
    "On top of that, ",
    "The key point is that ",
    "What really matters is that ",
    "So, ",
    "Now, ",
    "The bottom line is that ",
    "Remember, ",
)

CLAIM_SHORT_PRO = _bank(
    "claim_short_pro",
    "{ref_cap} would save lives.",
    "{ref_cap} helps {group} the most.",
    "{ref_cap} is better for the environment.",
    "{ref_cap} makes our communities safer.",
    "{ref_cap} would also boost the economy.",
    "{ref_cap} gives {group} more freedom.",
    "{ref_cap} is fairer to {group}.",
    "{ref_cap} would save taxpayers money in the long run.",
    "{ref_cap} protects {group} from real harm.",
    "{ref_cap} would make life easier for {group}.",
)

CLAIM_SHORT_CON = _bank(
    "claim_short_con",
    "{ref_cap} would hurt {group} the most.",
    "{ref_cap} costs far too much.",
    "{ref_cap} simply doesn't work.",
    "{ref_cap} takes away people's freedom.",
    "{ref_cap} would create more problems than it solves.",
    "{ref_cap} is unfair to {group}.",
    "{ref_cap} punishes {group} for no good reason.",
    "{ref_cap} would be almost impossible to enforce.",
    "{ref_cap} ignores what {group} actually need.",
    "{ref_cap} would waste a huge amount of money.",
)

EVIDENCE_NATURAL = _bank(
    "evidence_natural",
    "A {year} study of {group} found that {own_desc}.",
    "Research from {org} suggests that {own_desc}.",
    "According to {org}, {own_desc}.",
    "When researchers surveyed {num} {group}, they found that {own_desc}.",
    "Studies have shown that {own_desc}.",
    "Data from {place} shows that {own_desc}.",
    "A report by {org} found that {own_desc}.",
    "In fact, a survey by {org} found that {own_desc}.",
    "The numbers back this up: {share} of {group} {finding}.",
    "{share_cap} of {group} in {place} {finding}, according to {org}.",
    "When {place} {policy_action}, {share} of {group} {finding}.",
    "Take {place}, for example: after it {policy_action}, {group} {finding}.",
    "For example, when {place} {policy_action}, {group} {finding} within {years} years.",
    "My {relative} {experience}.",
    "A {person} I know {experience}.",
    "I've seen this firsthand: my {relative} {experience}.",
    "In {place}, {group} {finding} after {policy_noun}.",
    "Over {num} {group} took part in a trial in {place}, and {share} of them {finding}.",
    "Look at what happened in {place}, where {group} {finding} after {policy_noun}.",
    "Scientists at {org} measured this directly and found that {own_desc}.",
    "A {year} poll found that {share} of {group} agree.",
    "In one {place} school district, {share} of {group} {finding} after {policy_noun}.",
    "Experts estimate that {num} {group} are affected every single year.",
    "When I was in school, {experience_self}.",
    "In {year}, {org} reported that {own_desc}.",
)

REASONING_NATURAL = _bank(
    "reasoning_natural",
    "That means {own}.",
    "This matters because {own}.",
    "Think about it: {own}.",
    "The reason is that {own}.",
    "In other words, {own}.",
    "Put simply, {own}.",
    "And when that happens, {consequence}.",
    "So {consequence}.",
    "{consequence}.",
    "If that happens, {consequence}.",
    "Because of that, {consequence}.",
    "This is why {consequence}.",
    "That's a big deal, because {consequence}.",
    "It's simple: {consequence}.",
    "And that's important, since {own}.",
    "Which tells us that {consequence}.",
    "After all, {own}.",
    "The logic is simple: {own}.",
    "When you think about it, {consequence}.",
    "That's because {own}.",
)

CONCLUSION_SIGNPOST = _bank(
    "conclusion_signpost",
    "In conclusion, ",
    "To sum up, ",
    "In summary, ",
    "All in all, ",
    "Overall, ",
    "In short, ",
    "To conclude, ",
    "So, ",
    "So, in the end, ",
    "At the end of the day, ",
    "Ultimately, ",
    "Taking all of this into account, ",
    "When you put it all together, ",
    "For all these reasons, ",
    "So, to wrap up, ",
    "",
    "In the end, ",
    "To summarize, ",
    "So, all things considered, ",
    "Therefore, ",
    "",
    "Clearly, then, ",
    "That is why ",
    "And so, ",
    "",
)

CONCLUSION_BODY = _bank(
    "conclusion_body",
    "{stance_claim}",
    "{own}",
    "it is clear that {stance_claim}",
    "I urge you to {support} the motion",
    "the evidence shows that {stance_claim}",
    "we cannot afford to ignore this any longer",
    "{stance_claim}, and the sooner we act, the better",
    "{own}, and that is why {stance_claim}",
    "I hope you now agree that {stance_claim}",
    "the choice is clear: {stance_claim}",
    "{stance_claim}, for the sake of {group}",
    "{own}",
    "we owe it to {group} to get this right, so {stance_claim}",
    "I'm asking you to {support} the motion",
    "{stance_claim}",
)

CONCLUSION_CASUAL = _bank(
    "conclusion_casual",
    "So yeah, that's why I think {stance_claim}.",
    "And that's why {stance_claim}.",
    "That's why I think {stance_claim}.",
    "So, that's my case: {stance_claim}.",
    "So basically, {stance_claim}.",
    "Anyway, that's why I believe {stance_claim}.",
    "So that's it, {stance_claim}.",
    "And that's basically why {stance_claim}.",
    "So, yeah, {own}, and {stance_claim}.",
    "So I really think {stance_claim}.",
)

REBUTTAL_SETUP_NATURAL = _bank(
    "rebuttal_setup_natural",
    "{objectors} that {opp}.",
    "{objectors} {opp}.",
    "Now, you might be thinking that {opp}.",
    "I know some of you are thinking that {opp}.",
    "A common objection is that {opp}.",
    "There's an argument that {opp}.",
    "You'll hear people say that {opp}.",
    "{objectors} that {opp}, and I understand why.",
    "Of course, {objectors_mid} that {opp}.",
    "Some of you might believe that {opp}.",
)

REBUTTAL_RESPONSE_NATURAL = _bank(
    "rebuttal_response_natural",
    "{concession}but {counter_any}.",
    "However, {counter_any}.",
    "Yet {counter_any}.",
    "In reality, {counter_any}.",
    "The truth is that {counter_any}.",
    "Actually, {counter_any}.",
    "But the facts say otherwise: {counter_any}.",
    "That argument doesn't hold up, because {counter_any}.",
    "{counter_any}.",
    "{concession}the bigger picture is that {counter_any}.",
    "But here's what they miss: {counter_any}.",
    "Even so, {counter_any}.",
    "{concession}but look closer and {counter_any}.",
    "Well, {counter_any}.",
    "I'd answer that {counter_any}.",
)

REBUTTAL_ONE_LINE_NATURAL = _bank(
    "rebuttal_one_line_natural",
    "{objectors} that {opp}, but {counter_any}.",
    "{objectors} that {opp}; however, {counter_any}.",
    "While {objectors_mid} that {opp}, {counter_any}.",
    "Even if {opp}, {counter_any}.",
    "{objectors} {opp}, yet {counter_any}.",
    "Sure, {objectors_mid} that {opp}, but {counter_any}.",
    "{objectors} that {opp}, but that ignores the fact that {counter_any}.",
    "Some think {opp}, but in reality {counter_any}.",
    "{objectors} that {opp}, which misses the point, because {counter_any}.",
    "It's true that some people believe {opp}, but {counter_any}.",
)

HOOK_NATURAL = _bank(
    "hook_natural",
    "What if I told you that {own}?",
    "Ask yourself one question: what kind of future do we want for {group}?",
    "Let me start with a quick story.",
    "I want you to imagine something for a moment.",
    "How many of you know someone who has been affected by this?",
    "Picture a {person} trying to get through an ordinary week.",
    "Here's a question nobody seems to ask.",
    "Let me begin with something that surprised me.",
    "Think about the last time this affected you.",
    "Have you ever wondered why {group} keep getting left out of this conversation?",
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
    "policy_action": (
        "introduced a similar law", "tried this approach", "changed its rules", "ran a pilot program",
        "made the switch", "cut funding for it", "raised its budget", "banned it outright", "made it free",
        "brought in new rules", "reversed course", "rolled out the program nationwide",
    ),
    "policy_noun": (
        "a similar reform", "the new law", "the pilot program", "the ban", "the change", "the new policy",
        "the funding cuts", "the reform",
    ),
    "relative": (
        "cousin", "older brother", "aunt", "best friend", "neighbor", "mom", "dad", "uncle", "roommate",
        "grandfather", "younger sister", "teammate",
    ),
    "person": (
        "teacher", "nurse", "student", "small business owner", "single mother", "factory worker", "farmer",
        "bus driver", "college freshman", "retired veteran",
    ),
    "experience": (
        "spent three years on a waiting list", "works two jobs and still can't cover rent",
        "lost their job when the local factory closed", "saved over two thousand dollars in a single year",
        "was bullied online for months", "got a scholarship that changed everything",
        "had to drop out of college to support the family", "waited six hours in an emergency room",
        "pays almost half of their income in rent", "moved across the country to find work",
        "was fined for something they didn't even know was illegal", "struggled for years before anyone noticed",
        "now earns twice what they did five years ago", "missed a whole semester because of it",
    ),
    "experience_self": (
        "half my class had already experienced this", "I saw friends struggle with exactly this problem",
        "nobody ever explained this to us", "the rules changed and everything got better",
        "I watched this happen to people I care about", "we had no choice in the matter",
    ),
}

_ONES = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
)
_TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
VAGUE_SHARES = (
    "more than half", "nearly a third", "about a quarter", "almost two thirds", "three in four", "one in five",
    "roughly half", "the vast majority", "fewer than one in ten", "nearly half", "about a third",
    "almost all", "two out of three", "a small minority",
)
OBJECTORS_SING = ("My opponent", "The other side", "The opposition", "The previous speaker", "One critic",
                  "My friend across the aisle")
OBJECTORS_PLUR = ("Some people", "Critics", "Opponents", "Some parents", "Skeptics", "Many people", "Others",
                  "People", "Some experts", "A lot of people", "Some teachers", "Business owners")
VERBS_SING = ("says", "argues", "claims", "believes", "insists", "keeps saying", "said", "argued", "claimed",
              "suggested", "will tell you", "might say", "told us")
VERBS_PLUR = ("say", "argue", "claim", "believe", "worry", "insist", "think", "point out", "said", "argued",
              "will tell you", "might say", "complain")


def number_words(n: int, rng: random.Random | None = None) -> str:
    """214 -> 'two hundred and fourteen'. Tens are joined with a space or a hyphen."""
    if n < 20:
        return _ONES[n]
    if n < 100:
        t, o = divmod(n, 10)
        joiner = "-" if rng is not None and rng.random() < 0.4 else " "
        return _TENS[t] + ("" if o == 0 else joiner + _ONES[o])
    if n < 1000:
        h, r = divmod(n, 100)
        return f"{_ONES[h]} hundred" + ("" if r == 0 else " and " + number_words(r, rng))
    if n < 1_000_000:
        th, r = divmod(n, 1000)
        rest = "" if r == 0 else (" and " if r < 100 else " ") + number_words(r, rng)
        return f"{number_words(th, rng)} thousand{rest}"
    m, r = divmod(n, 1_000_000)
    return f"{number_words(m, rng)} million" + ("" if r == 0 else " " + number_words(r, rng))


def year_words(y: int) -> str:
    """2019 -> 'twenty nineteen', 2005 -> 'two thousand and five', 1998 -> 'nineteen ninety eight'."""
    if y == 2000:
        return "two thousand"
    if 2000 < y < 2010:
        return f"two thousand and {_ONES[y - 2000]}"
    hi, lo = divmod(y, 100)
    if lo == 0:
        return f"{number_words(hi)} hundred"
    return f"{number_words(hi)} {'oh ' + _ONES[lo] if lo < 10 else number_words(lo)}"


def _number(rng: random.Random, n: int) -> str:
    if rng.random() < 0.5:
        return f"{n:,}" if n >= 10_000 or rng.random() < 0.5 else str(n)
    return number_words(n, rng)


def _share(rng: random.Random) -> str:
    if rng.random() < 0.45:
        return rng.choice(VAGUE_SHARES)
    return f"{_number(rng, rng.randint(5, 95))} percent"


def _objectors(rng: random.Random) -> str:
    if rng.random() < 0.35:
        return f"{rng.choice(OBJECTORS_SING)} {rng.choice(VERBS_SING)}"
    return f"{rng.choice(OBJECTORS_PLUR)} {rng.choice(VERBS_PLUR)}"


def _mid(text: str) -> str:
    """Lower-case a phrase for use mid-sentence, keeping 'I'."""
    return text if text.startswith("I ") else text[0].lower() + text[1:]


def fill(template: str, rng: random.Random, ctx: dict[str, str], split: str, capitalize: bool = True) -> str:
    """Fill every {slot} of a template. Context keys win over random slot banks."""
    values: dict[str, str] = {}
    for _, field_name, _, _ in string.Formatter().parse(template):
        if not field_name or field_name in values:
            continue
        if field_name in ctx:
            values[field_name] = ctx[field_name]
        elif field_name == "year":
            y = rng.randint(1995, 2025)
            values[field_name] = str(y) if rng.random() < 0.55 else year_words(y)
        elif field_name == "pct":
            values[field_name] = _number(rng, rng.randint(5, 95))
        elif field_name == "num" and rng.random() < 0.5:
            values[field_name] = _number(rng, rng.choice((200, 350, 500, 1200, 2000, 3000, 5000, 10_000, 40_000)))
        elif field_name in ("share", "share_cap"):
            values[field_name] = _share(rng)
        elif field_name == "objectors":
            values[field_name] = _objectors(rng)
        elif field_name == "objectors_mid":
            values[field_name] = _mid(_objectors(rng))
        elif field_name == "ref_cap":
            ref = ctx.get("ref") or rng.choice(SLOTS["ref"])
            values[field_name] = ref[0].upper() + ref[1:]
        elif field_name == "counter_any":
            values[field_name] = (ctx["own"] if "own" in ctx and rng.random() < 0.5
                                  else fill(COUNTER.pick(rng, split), rng, ctx, split, capitalize=False))
        elif field_name == "concession":
            values[field_name] = rng.choice(("", "", "That may be true, ", "That's a fair point, ",
                                             "I understand the concern, ", "Sure, ", "It sounds convincing, ",
                                             "I hear that, ", "Maybe so, "))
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
