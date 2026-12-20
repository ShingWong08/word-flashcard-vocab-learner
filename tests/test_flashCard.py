from datetime import date

from word_flashcard_vocab_learner.flashCard import Card

LOOKUP = {
    "word": "ambiguous",
    "definitions": ["open to more than one meaning", "uncertain"],
    "examples": [["The ending is ambiguous."], []],
}


def testFromLookupStartsInBoxOneAndDueToday():
    card = Card.fromLookup(LOOKUP, translation="含糊不清")

    assert card.word == "ambiguous"
    assert card.definitions == ["open to more than one meaning", "uncertain"]
    assert card.examples == [["The ending is ambiguous."], []]
    assert card.translation == "含糊不清"
    assert card.box == 1
    assert card.nextReview == date.today().isoformat()
    assert card.timesReviewed() == 0


def testFromLookupCopiesLists():
    card = Card.fromLookup(LOOKUP)
    card.examples[0].append("changed")

    assert LOOKUP["examples"][0] == ["The ending is ambiguous."]


def testToDictAndFromDictRoundTrip():
    card = Card(
        "cat",
        ["a small animal"],
        [["The cat sat."]],
        "貓",
        stability=5.5,
        difficulty=4.2,
        lastReview="2026-11-26",
        nextReview="2026-12-01",
        correctCount=4,
        wrongCount=1,
        addedOn="2026-11-01",
    )

    assert Card.fromDict(card.toDict()) == card
    assert "box" not in card.toDict()


def testFromDictIgnoresUnknownKeysAndFillsDefaults():
    card = Card.fromDict(
        {"word": "cat", "definitions": ["a pet"], "someFutureField": 1}
    )

    assert card.word == "cat"
    assert card.examples == []
    assert card.box == 1


def testFromDictRepairsMissingOrWrongValues():
    card = Card.fromDict(
        {
            "word": "  cat  ",
            "definitions": None,
            "examples": None,
            "translation": 5,
            "box": None,
            "nextReview": "not a date",
            "correctCount": "2",
            "wrongCount": None,
            "addedOn": None,
        }
    )

    assert card.word == "cat"
    assert card.definitions == []
    assert card.examples == []
    assert card.translation == ""
    assert card.box == 1
    assert card.nextReview == date.today().isoformat()
    assert card.correctCount == 2
    assert card.wrongCount == 0
    assert card.addedOn == date.today().isoformat()


def testFromDictKeepsTheBoxInsideOneToFive():
    assert Card.fromDict({"word": "cat", "definitions": [], "box": 0}).box == 1
    assert Card.fromDict({"word": "cat", "definitions": [], "box": 9}).box == 5


def testFromDictMovesAnOldLeitnerCardToFSRS():
    card = Card.fromDict(
        {
            "word": "cat",
            "definitions": [],
            "box": 3,
            "nextReview": "2026-12-05",
            "correctCount": 3,
            "wrongCount": 1,
        }
    )

    # It stays in box 3: the old wait of box 3 (4 days) becomes its stability.
    assert (card.box, card.stability, card.lastReview) == (3, 4.0, "2026-12-01")
    assert 2 < card.difficulty < 6.5


def testFromDictKeepsANeverReviewedOldCardNew():
    card = Card.fromDict({"word": "cat", "definitions": [], "box": 1})

    assert (card.stability, card.difficulty, card.lastReview) == (0.0, 0.0, "")


def testFromDictRepairsTheMemoryState():
    def load(**values):
        return Card.fromDict(
            {"word": "cat", "definitions": [], "nextReview": "2026-12-05", **values}
        )

    assert load(stability=-3, difficulty=4).stability == 0.0
    assert load(stability="3", difficulty=99).difficulty == 10.0
    assert load(stability=3, difficulty=5, lastReview="soon").lastReview == (
        "2026-12-02"
    )
    assert load(stability=True, difficulty=5).stability == 0.0


def testFromDictNeedsAWord():
    import pytest

    with pytest.raises(ValueError, match="no word"):
        Card.fromDict({"definitions": ["a pet"]})
