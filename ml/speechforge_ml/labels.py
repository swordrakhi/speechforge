"""Label vocabularies shared by the corpus builder, the model and the backend."""

ROLES: list[str] = [
    "thesis",
    "claim",
    "evidence",
    "reasoning",
    "rebuttal",
    "transition",
    "conclusion",
    "other",
]
ROLE2ID: dict[str, int] = {r: i for i, r in enumerate(ROLES)}

# Words/phrases that *can* be fillers. Whether a given occurrence is a filler
# depends on context ("I like dogs" vs "it was, like, huge"); the model decides.
FILLED_PAUSES = {"um", "uh", "er", "ah", "hmm", "erm", "uhm", "mm"}
DISCOURSE_FILLERS = {
    "like",
    "you know",
    "i mean",
    "so",
    "basically",
    "actually",
    "literally",
    "kind of",
    "sort of",
    "right",
    "okay",
    "well",
}
