from datetime import date

import pytest

from word_flashcard_vocab_learner import fsrsScheduler
from word_flashcard_vocab_learner.flashCard import Card

TODAY = date(2026, 11, 18)


def makeCard(stability=0.0, difficulty=0.0, lastReview="", nextReview="2026-11-18"):
    return Card(
        "cat",
        ["a pet"],
        stability=stability,
        difficulty=difficulty,
        lastReview=lastReview,
        nextReview=nextReview,
    )


def testNewCardAnsweredRightComesBackInTwoDays():
    card = makeCard()
    fsrsScheduler.recordAnswer(card, True, TODAY)

    assert card.stability == pytest.approx(2.3065)
    assert card.difficulty == pytest.approx(2.1181, abs=1e-4)
    assert (card.box, card.lastReview, card.nextReview) == (
        2,
        "2026-11-18",
        "2026-11-20",
    )
    assert (card.correctCount, card.wrongCount) == (1, 0)


def testNewCardAnsweredWrongComesBackTomorrow():
    card = makeCard()
    fsrsScheduler.recordAnswer(card, False, TODAY)

    assert card.stability == pytest.approx(0.212)
    assert (card.box, card.nextReview) == (1, "2026-11-19")
    assert (card.correctCount, card.wrongCount) == (0, 1)


def testStatesMatchTheReferenceFSRS():
    # Computed with py-fsrs 6.3.4 (Scheduler with its default parameters).
    expected = [
        (0, True, 2.3065, 2.118103970459016),
        (2, True, 10.964332335820698, 2.111214235785395),
        (10, False, 1.5221381549648938, 7.392238132342694),
        (1, True, 3.536601819425199, 7.38007426350719),
    ]
    stability, difficulty = 0.0, 0.0

    for eachGap, eachIsCorrect, eachStability, eachDifficulty in expected:
        stability, difficulty = fsrsScheduler.reviewState(
            stability, difficulty, eachGap, eachIsCorrect
        )
        assert stability == pytest.approx(eachStability, rel=1e-12)
        assert difficulty == pytest.approx(eachDifficulty, rel=1e-12)


def testWrongAnswerShrinksStabilityAndRaisesDifficulty():
    card = makeCard(stability=10, difficulty=5, lastReview="2026-11-08")
    fsrsScheduler.recordAnswer(card, False, TODAY)

    assert card.stability < 2
    assert card.difficulty > 5
    assert card.box == 1


def testLateRightAnswerGrowsStabilityMore():
    onTime = fsrsScheduler.reviewState(10, 5, 10, True)[0]
    late = fsrsScheduler.reviewState(10, 5, 30, True)[0]

    assert 10 < onTime < late


def testHarderWordGrowsSlower():
    easyWord = fsrsScheduler.reviewState(10, 2, 10, True)[0]
    hardWord = fsrsScheduler.reviewState(10, 9, 10, True)[0]

    assert hardWord < easyWord


def testSameDayReviewChangesStabilityLittle():
    stability = fsrsScheduler.reviewState(5, 5, 0, True)[0]

    assert 5 <= stability < 6


def testRecallProbability():
    assert fsrsScheduler.recallProbability(7, 7) == pytest.approx(0.9)
    assert fsrsScheduler.recallProbability(7, 0) == pytest.approx(1)
    assert fsrsScheduler.recallProbability(7, 30) < 0.9
    assert fsrsScheduler.recallProbability(0, 5) == 0


def testIntervalDays():
    assert fsrsScheduler.intervalDays(0.212) == 1
    assert fsrsScheduler.intervalDays(10.96) == 11
    assert fsrsScheduler.intervalDays(5000) == fsrsScheduler.MAX_INTERVAL_DAYS


def testBoxFor():
    assert [
        fsrsScheduler.boxFor(eachStability)
        for eachStability in [0, 1.99, 2, 3.9, 4, 7, 13.9, 14, 400]
    ] == [1, 1, 2, 2, 3, 4, 4, 5, 5]


def testFromLeitnerBox():
    assert fsrsScheduler.fromLeitnerBox(1, 0, 0) == (0.0, 0.0)

    stability, difficulty = fsrsScheduler.fromLeitnerBox(3, 3, 1)
    assert stability == 4.0
    assert difficulty == pytest.approx(2.1181 + 0.25 * (6.4133 - 2.1181), abs=1e-4)

    assert fsrsScheduler.fromLeitnerBox(5, 0, 0)[0] == 14.0


def testUnreadableLastReviewCountsAsOnTime():
    card = makeCard(stability=4, difficulty=5, lastReview="not a date")

    assert fsrsScheduler.daysSinceReview(card, TODAY) == 4


def testIsDue():
    assert fsrsScheduler.isDue(makeCard(nextReview="2026-11-18"), TODAY) is True
    assert fsrsScheduler.isDue(makeCard(nextReview="2026-11-19"), TODAY) is False
    assert fsrsScheduler.isDue(makeCard(nextReview="not a date"), TODAY) is True


def testDescribeNextReview():
    assert (
        fsrsScheduler.describeNextReview(makeCard(nextReview="2026-11-18"), TODAY)
        == "today"
    )
    assert (
        fsrsScheduler.describeNextReview(makeCard(nextReview="2026-11-19"), TODAY)
        == "tomorrow"
    )
    assert (
        fsrsScheduler.describeNextReview(makeCard(nextReview="2026-11-22"), TODAY)
        == "in 4 days"
    )
