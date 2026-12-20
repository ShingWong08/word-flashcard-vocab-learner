"""
Spaced repetition with FSRS-6, the Free Spaced Repetition Scheduler (the scheduler of
Anki since version 23.10).

Each card keeps two numbers. Stability is how many days the word is remembered with a
90% chance; difficulty runs from 1 (easy) to 10 (hard). A right answer makes stability
grow, more for an easy word and more when the word was nearly forgotten; a wrong answer
makes it shrink. The next review is planned for the day recall is expected to fall to
90%, so every word gets its own interval instead of the same fixed waits.

Formulas: https://github.com/open-spaced-repetition/fsrs4anki/wiki/The-Algorithm
"""

import bisect
import math
from datetime import date, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from word_flashcard_vocab_learner.flashCard import Card

# The FSRS-6 default parameters (as in py-fsrs 6), fitted by the FSRS project on a large
# set of Anki reviews, so the scheduler works before it has seen this student's answers.
PARAMETERS = (
    0.212,
    1.2931,
    2.3065,
    8.2956,
    6.4133,
    0.8334,
    3.0194,
    0.001,
    1.8722,
    0.1666,
    0.796,
    1.4835,
    0.0614,
    0.2629,
    1.6483,
    0.6014,
    1.8729,
    0.5425,
    0.0912,
    0.0658,
    0.1542,
)
DECAY = -PARAMETERS[20]
# Makes recall exactly 90% when the days since the last review equal the stability.
FACTOR = 0.9 ** (1 / DECAY) - 1

# FSRS ratings. The app only knows right (Good) and wrong (Again); Easy is the rating
# that FSRS pulls difficulty back towards.
AGAIN = 1
GOOD = 3
EASY = 4

MIN_DIFFICULTY = 1.0
MAX_DIFFICULTY = 10.0
MIN_STABILITY = 0.001
# Longest wait between two reviews, so even a well-known word comes back once a year.
MAX_INTERVAL_DAYS = 365

# Boxes 1 to 5 group the cards by stability for the screens. Boxes 2 to 5 start at the
# waits of the Leitner boxes used before version 0.2.0, so a card keeps its box when an
# old deck is loaded.
MIN_BOX = 1
MAX_BOX = 5
BOX_STABILITY_DAYS = (2, 4, 7, 14)
LEITNER_INTERVAL_DAYS = {1: 1, 2: 2, 3: 4, 4: 7, 5: 14}


def recordAnswer(card: "Card", isCorrect: bool, today: date) -> None:
    """
    Update a card after it has been reviewed, and plan its next review for the day its
    recall is expected to fall to 90%.

    Parameters:
        Mandatory:
            - card (Card): The card that was reviewed. It is changed in place: its
              stability, difficulty, lastReview, nextReview and correctCount or
              wrongCount.
            - isCorrect (bool): True if the answer was right, False if it was wrong.
            - today (date): The day of the review, which the next review is counted
              from.
    """

    card.stability, card.difficulty = reviewState(
        card.stability,
        card.difficulty,
        daysSinceReview(card, today),
        isCorrect,
    )

    if isCorrect:
        card.correctCount += 1
    else:
        card.wrongCount += 1

    card.lastReview = today.isoformat()
    card.nextReview = (today + timedelta(days=intervalDays(card.stability))).isoformat()


def reviewState(
    stability: float, difficulty: float, elapsedDays: float, isCorrect: bool
) -> tuple[float, float]:
    """
    Work out a card's memory after one answer.

    Parameters:
        Mandatory:
            - stability (float): Days the word is remembered with a 90% chance before
              this answer; 0 for a word that was never reviewed.
            - difficulty (float): Difficulty from 1 to 10 before this answer (ignored
              for a word that was never reviewed).
            - elapsedDays (float): Days since the last review; under 1 means a second
              review on the same day.
            - isCorrect (bool): True for a right answer, False for a wrong one.
    Returns:
        tuple[float, float]: The new stability and difficulty.
    Example:
        (0, 0, 0, True) -> (2.3065, 2.118...): a new word answered right is planned
        again in 2 days.
    """

    rating = GOOD if isCorrect else AGAIN

    if stability <= 0:
        return PARAMETERS[rating - 1], clampDifficulty(initialDifficulty(rating))

    if elapsedDays < 1:
        newStability = sameDayStability(stability, rating)
    elif isCorrect:
        newStability = recallStability(
            stability, difficulty, recallProbability(stability, elapsedDays)
        )
    else:
        newStability = forgetStability(
            stability, difficulty, recallProbability(stability, elapsedDays)
        )

    return max(newStability, MIN_STABILITY), nextDifficulty(difficulty, rating)


def recallProbability(stability: float, elapsedDays: float) -> float:
    """
    Chance that a word is still remembered some days after its last review (the FSRS-6
    forgetting curve).

    Parameters:
        Mandatory:
            - stability (float): The card's stability in days.
            - elapsedDays (float): Days since the last review.
    Returns:
        float: A probability from 0 to 1: 0.9 when elapsedDays equals the stability,
        and 0 for a word that was never reviewed (stability 0).
    """

    if stability <= 0:
        return 0.0

    return (1 + FACTOR * max(0.0, elapsedDays) / stability) ** DECAY


def initialDifficulty(rating: int) -> float:
    """
    Difficulty of a word after its first answer, not yet kept between 1 and 10.

    Parameters:
        Mandatory:
            - rating (int): AGAIN, GOOD or EASY.
    Returns:
        float: 6.41 for AGAIN and 2.12 for GOOD; EASY gives a value below 1.
    """

    return PARAMETERS[4] - math.exp(PARAMETERS[5] * (rating - 1)) + 1


def clampDifficulty(difficulty: float) -> float:
    """
    Keep a difficulty between MIN_DIFFICULTY (1) and MAX_DIFFICULTY (10).
    """

    return min(MAX_DIFFICULTY, max(MIN_DIFFICULTY, difficulty))


def nextDifficulty(difficulty: float, rating: int) -> float:
    """
    Difficulty after an answer: up after a wrong answer, down after a right one, changing
    less as it nears 10, and pulled a little towards that of an easy word.

    Parameters:
        Mandatory:
            - difficulty (float): The difficulty before the answer.
            - rating (int): AGAIN or GOOD.
    Returns:
        float: The new difficulty, from 1 to 10.
    """

    change = -PARAMETERS[6] * (rating - 3)
    dampedDifficulty = difficulty + change * (10 - difficulty) / 9

    return clampDifficulty(
        PARAMETERS[7] * initialDifficulty(EASY) + (1 - PARAMETERS[7]) * dampedDifficulty
    )


def sameDayStability(stability: float, rating: int) -> float:
    """
    Stability after a second review on the same day, which says little about long-term
    memory.

    Parameters:
        Mandatory:
            - stability (float): The stability before the answer.
            - rating (int): AGAIN or GOOD.
    Returns:
        float: The new stability; a right answer never lowers it.
    """

    growth = math.exp(PARAMETERS[17] * (rating - 3 + PARAMETERS[18]))
    growth *= stability ** -PARAMETERS[19]

    if rating >= GOOD:
        growth = max(growth, 1.0)

    return stability * growth


def recallStability(stability: float, difficulty: float, recall: float) -> float:
    """
    Stability after a right answer. It grows more for an easy word, for a word that is
    not yet well known, and when the answer came close to forgetting (low recall).

    Parameters:
        Mandatory:
            - stability (float): The stability before the answer.
            - difficulty (float): The difficulty before the answer.
            - recall (float): The chance of recall at the moment of the answer (see
              recallProbability).
    Returns:
        float: The new stability, at least the old one.
    """

    growth = math.exp(PARAMETERS[8]) * (11 - difficulty)
    growth *= stability ** -PARAMETERS[9]
    growth *= math.exp((1 - recall) * PARAMETERS[10]) - 1

    return stability * (1 + growth)


def forgetStability(stability: float, difficulty: float, recall: float) -> float:
    """
    Stability after a wrong answer: much lower than before, but higher for a word that
    was known for long.

    Parameters:
        Mandatory:
            - stability (float): The stability before the answer.
            - difficulty (float): The difficulty before the answer.
            - recall (float): The chance of recall at the moment of the answer.
    Returns:
        float: The new stability, never above the old one.
    """

    longTermStability = PARAMETERS[11] * difficulty ** -PARAMETERS[12]
    longTermStability *= (stability + 1) ** PARAMETERS[13] - 1
    longTermStability *= math.exp((1 - recall) * PARAMETERS[14])

    return min(longTermStability, stability / math.exp(PARAMETERS[17] * PARAMETERS[18]))


def intervalDays(stability: float) -> int:
    """
    Days to wait before the next review: the day recall falls to 90%, which by the
    definition of stability is the stability itself.

    Parameters:
        Mandatory:
            - stability (float): The card's stability in days.
    Returns:
        int: The stability rounded to whole days, at least 1 and at most
        MAX_INTERVAL_DAYS (365).
    """

    return max(1, min(round(stability), MAX_INTERVAL_DAYS))


def daysSinceReview(card: "Card", today: date) -> int:
    """
    Days since a card's last review.
    A card whose last review date is missing or unreadable is taken to be reviewed on
    time, i.e. when its stability says.

    Parameters:
        Mandatory:
            - card (Card): The card.
            - today (date): The day to count to.
    Returns:
        int: The days since the last review, at least 0.
    """

    try:
        lastReview = date.fromisoformat(card.lastReview)
    except (TypeError, ValueError):
        return intervalDays(card.stability)

    return max(0, (today - lastReview).days)


def boxFor(stability: float) -> int:
    """
    The box from 1 to 5 a card is shown in, by how long it is remembered.

    Parameters:
        Mandatory:
            - stability (float): The card's stability in days.
    Returns:
        int: 1 under 2 days (also a new card), 2 from 2 days, 3 from 4 days, 4 from 7
        days and 5 from 14 days.
    """

    return MIN_BOX + bisect.bisect_right(BOX_STABILITY_DAYS, stability)


def fromLeitnerBox(box: int, correctCount: int, wrongCount: int) -> tuple[float, float]:
    """
    Estimate the stability and difficulty of a card saved before version 0.2.0, which
    only kept a Leitner box.

    Parameters:
        Mandatory:
            - box (int): The old box, from 1 to 5.
            - correctCount (int): Right answers so far.
            - wrongCount (int): Wrong answers so far.
    Returns:
        tuple[float, float]: (0, 0) for a card that was never reviewed. Otherwise the
        stability is the old wait of its box (so it stays in the same box), and the
        difficulty goes from that of a word first answered right (2.12) to that of one
        first answered wrong (6.41), by the share of wrong answers.
    """

    answerCount = correctCount + wrongCount

    if box <= MIN_BOX and answerCount == 0:
        return 0.0, 0.0

    wrongShare = wrongCount / answerCount if answerCount else 0.0
    easiestDifficulty = initialDifficulty(GOOD)
    hardestDifficulty = initialDifficulty(AGAIN)

    return float(LEITNER_INTERVAL_DAYS[box]), easiestDifficulty + wrongShare * (
        hardestDifficulty - easiestDifficulty
    )


def isDue(card: "Card", today: date) -> bool:
    """
    Tell whether the card should be reviewed on a given day.
    A card with an unreadable date is treated as due.

    Parameters:
        Mandatory:
            - card (Card): The card to check.
            - today (date): The day to check for. A card whose next review date is on
              or before this day is due (overdue cards are due too).
    Returns:
        bool: True if the card is due, otherwise False.
    """

    try:
        reviewDate = date.fromisoformat(card.nextReview)
    except (TypeError, ValueError):
        return True

    return reviewDate <= today


def describeNextReview(card: "Card", today: date) -> str:
    """
    Describe when the card comes back, in words for the user.

    Parameters:
        Mandatory:
            - card (Card): The card, usually just after recordAnswer changed it.
            - today (date): The day to count from.
    Returns:
        str: "today" (also for an overdue card or an unreadable date), "tomorrow", or
        "in N days", e.g. "in 4 days".
    """

    try:
        reviewDate = date.fromisoformat(card.nextReview)
    except (TypeError, ValueError):
        return "today"

    daysLeft = (reviewDate - today).days

    if daysLeft <= 0:
        return "today"

    if daysLeft == 1:
        return "tomorrow"

    return f"in {daysLeft} days"
