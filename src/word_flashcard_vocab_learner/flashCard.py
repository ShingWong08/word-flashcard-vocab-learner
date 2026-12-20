import math
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

from word_flashcard_vocab_learner import fsrsScheduler


def todayISO() -> str:
    """
    Return today's date as an ISO string, e.g. "2026-11-18".
    """

    return date.today().isoformat()


def _asCount(value: object) -> int:
    """
    Turn a counter loaded from a deck file into a whole number.
    A value that is missing, null or not a number counts as 0, so a hand-edited deck
    cannot break the screens.

    Parameters:
        Mandatory:
            - value (object): The value read from deck.json, e.g. 3, 2.7, "4", "-2",
              None or True.
    Returns:
        int: The value as a whole number of at least 0. A float is cut down to a whole
        number (2.7 -> 2), a string of digits is read as a number ("4" -> 4), a
        negative number becomes 0, and True / False or anything else becomes 0.
    """

    if isinstance(value, bool):
        return 0

    if isinstance(value, (int, float)):
        return max(0, int(value))

    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return max(0, int(value.strip()))

    return 0


def _asBox(value: object) -> int:
    """
    Turn the Leitner box of a deck saved before version 0.2.0 into a box number from 1
    to 5.

    Parameters:
        Mandatory:
            - value (object): The box read from deck.json, e.g. 3, "3", 9 or None.
    Returns:
        int: The box, read like a counter (see _asCount) and then kept between 1 and 5:
        a missing value or 0 becomes 1, and 9 becomes 5.
    """

    return min(fsrsScheduler.MAX_BOX, max(fsrsScheduler.MIN_BOX, _asCount(value)))


def _asNumber(value: object) -> float | None:
    """
    Turn a stability or difficulty loaded from a deck file into a number.

    Parameters:
        Mandatory:
            - value (object): The value read from deck.json, e.g. 2.3, 7, "2.3", None
              or True.
    Returns:
        float | None: The value as a float, or None when it is missing, not a number,
        True / False, or not finite (NaN or infinity).
    """

    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None

    try:
        number = float(value)
    except ValueError:
        return None

    return number if math.isfinite(number) else None


def _readDate(value: object) -> str:
    """
    Return an ISO date loaded from a deck file, or "" when it is missing or not a date.

    Parameters:
        Mandatory:
            - value (object): The date read from deck.json, e.g. "2026-11-18",
              " 2026-11-18 " (spaces are ignored), "soon" or None.
    Returns:
        str: The date as "YYYY-MM-DD", or "" when the value is not a string or not a
        real date (e.g. "2026-02-30").
    """

    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip()).isoformat()
        except ValueError:
            pass

    return ""


def _asDate(value: object) -> str:
    """
    Return an ISO date loaded from a deck file, or today when it is missing or not a
    date (see _readDate).
    """

    return _readDate(value) or todayISO()


@dataclass
class Card:
    """
    One flashcard: an English word on the front, its meaning on the back,
    plus the memory state and next review date used for spaced repetition (see
    fsrsScheduler).

    Fields:
        - word (str): The English word (the spelling the dictionary matched).
        - definitions (list[str]): English definitions from the dictionary.
        - examples (list[list[str]]): examples[i] holds the example sentences of
          definitions[i].
        - translation (str): Chinese translation, filled by the AI tutor when available.
        - stability (float): Days the word is remembered with a 90% chance; 0 for a
          card that was never reviewed.
        - difficulty (float): From 1 (easy) to 10 (hard); 0 for a card that was never
          reviewed.
        - lastReview (str): ISO date of the last review, "" for a new card.
        - nextReview (str): ISO date when the card is due again.
        - correctCount (int): How many reviews were answered correctly.
        - wrongCount (int): How many reviews were answered wrongly.
        - addedOn (str): ISO date when the card was added.
    """

    word: str
    definitions: list[str]
    examples: list[list[str]] = field(default_factory=list)
    translation: str = ""
    stability: float = 0.0
    difficulty: float = 0.0
    lastReview: str = ""
    nextReview: str = field(default_factory=todayISO)
    correctCount: int = 0
    wrongCount: int = 0
    addedOn: str = field(default_factory=todayISO)

    @property
    def box(self) -> int:
        """
        The box from 1 (new or forgotten) to 5 (remembered for 14 days or more) the card
        is shown in, worked out from its stability (see fsrsScheduler.boxFor).
        """

        return fsrsScheduler.boxFor(self.stability)

    @classmethod
    def fromLookup(cls, result: dict, translation: str = "") -> "Card":
        """
        Create a new card from the dict returned by getWordDefinition.
        A new card has no memory state yet (box 1), is due today and has no answers.

        Parameters:
            Mandatory:
                - result (dict): The dictionary result: {"word": str, "definitions":
                  list[str], "examples": list[list[str]]}. Its lists are copied, so
                  changing the card later does not change the result.
            Optional:
                - translation (str): The Chinese translation of the word.
                  Default: "" (no translation).
        Returns:
            Card: The new card.
        """

        return cls(
            word=result["word"],
            definitions=list(result["definitions"]),
            examples=[list(eachExamples) for eachExamples in result["examples"]],
            translation=translation,
        )

    @classmethod
    def fromDict(cls, data: dict) -> "Card":
        """
        Create a card from a dict loaded from the deck file.
        Unknown keys are ignored, so older or newer deck files still load,
        and a hand-edited value of the wrong type or a missing value is repaired
        instead of breaking the screens later.

        Parameters:
            Mandatory:
                - data (dict): One entry of deck.json, with the keys of the Card fields
                  (word, definitions, examples, translation, stability, difficulty,
                  lastReview, nextReview, correctCount, wrongCount, addedOn). A deck
                  saved before version 0.2.0 has a Leitner "box" instead of stability
                  and difficulty.
        Returns:
            Card: The card. Spaces around the word are removed; definitions and
            examples that are not lists become empty lists, and their items become
            strings; a translation that is not a string becomes ""; the counters
            become whole numbers of at least 0 (see _asCount); and nextReview or
            addedOn that is missing or wrong becomes today (see _asDate).
            Without a readable stability and difficulty (an old deck), both are
            estimated from the box and the answers (see fsrsScheduler.fromLeitnerBox),
            so the card stays in its box. A negative stability becomes 0 (a new card),
            the difficulty is kept between 1 and 10, and a reviewed card without a
            readable lastReview is taken to be last reviewed one interval before
            nextReview.
        Raises:
            ValueError: When the entry is not a dict, or has no word (missing, not a
            string, or only spaces).
        """

        if not isinstance(data, dict):
            raise ValueError("one entry of the deck file is not a card")

        word = data.get("word")
        if not isinstance(word, str) or not word.strip():
            raise ValueError("one card of the deck file has no word")

        definitions = data.get("definitions")
        examples = data.get("examples")
        translation = data.get("translation")

        if isinstance(examples, list):
            examples = [
                (
                    [str(eachLine) for eachLine in eachExample]
                    if isinstance(eachExample, list)
                    else []
                )
                for eachExample in examples
            ]
        else:
            examples = []

        correctCount = _asCount(data.get("correctCount"))
        wrongCount = _asCount(data.get("wrongCount"))
        nextReview = _asDate(data.get("nextReview"))
        stability = _asNumber(data.get("stability"))
        difficulty = _asNumber(data.get("difficulty"))

        if stability is None or difficulty is None:
            stability, difficulty = fsrsScheduler.fromLeitnerBox(
                _asBox(data.get("box")), correctCount, wrongCount
            )

        lastReview = ""

        if stability > 0:
            difficulty = fsrsScheduler.clampDifficulty(difficulty)
            lastReview = (
                _readDate(data.get("lastReview"))
                or (
                    date.fromisoformat(nextReview)
                    - timedelta(days=fsrsScheduler.intervalDays(stability))
                ).isoformat()
            )
        else:
            stability, difficulty = 0.0, 0.0

        return cls(
            word=word.strip(),
            definitions=(
                [str(each) for each in definitions]
                if isinstance(definitions, list)
                else []
            ),
            examples=examples,
            translation=translation if isinstance(translation, str) else "",
            stability=stability,
            difficulty=difficulty,
            lastReview=lastReview,
            nextReview=nextReview,
            correctCount=correctCount,
            wrongCount=wrongCount,
            addedOn=_asDate(data.get("addedOn")),
        )

    def toDict(self) -> dict:
        """
        Return the card as a plain dict that can be saved as JSON.
        """

        return asdict(self)

    def timesReviewed(self) -> int:
        return self.correctCount + self.wrongCount
