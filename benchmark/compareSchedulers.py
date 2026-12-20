"""
Compare how well two schedulers predict whether a word is still remembered, on 193
million real English-vocabulary reviews from MaiMemo:

- FSRS-6, the scheduler of this app since version 0.2.0 (fsrsScheduler.py);
- the fixed Leitner boxes of version 0.1.x (1, 2, 4, 7 and 14 days).

Each row of the data is a group of learners who saw a word with the same history of
answers and waits; it says how many of them recalled it at the next review. Both
schedulers replay that history and predict the chance of recall, with the same
forgetting curve, so only their estimate of the memory differs. A scheduler that
predicts recall better can plan each review for the day the word is about to be
forgotten, instead of too early (a wasted review) or too late (a forgotten word).

Data: Ye, Su and Cao, "A Stochastic Shortest Path Algorithm for Optimizing Spaced
Repetition Scheduling", KDD 2022, https://doi.org/10.7910/DVN/VAGUL0 (CC BY-NC 4.0).

Usage: python benchmark/compareSchedulers.py [path/to/opensource_dataset_forgetting_curve.tsv]
Without a path, the data is downloaded into benchmark/data/ (593 KB) the first time.
"""

import csv
import hashlib
import math
import subprocess
import sys
import urllib.request
from pathlib import Path

from word_flashcard_vocab_learner import fsrsScheduler

DATA_URL = "https://dataverse.harvard.edu/api/access/datafile/5857525"
ARCHIVE_MD5 = "d61fda6efe351cdd9d240d3adbb00438"
DATA_FOLDER = Path(__file__).parent / "data"
ARCHIVE_NAME = "opensource_dataset_forgetting_curve.tsv.7z"
TABLE_NAME = "opensource_dataset_forgetting_curve.tsv"
DOWNLOAD_TIMEOUT_SECONDS = 120
# Keeps the log loss finite when a prediction is 0 or 1.
PROBABILITY_LIMIT = 1e-6
# Scales tried for the Leitner waits: 1/64 to 64 times, in steps of 2 ** (1/8).
LEITNER_SCALES = [2 ** (eachStep / 8) for eachStep in range(-48, 49)]


def main() -> None:
    """
    Load the MaiMemo data, replay every history through both schedulers and print the
    log loss and RMSE of their predictions (lower is better).
    """

    tablePath = Path(sys.argv[1]) if len(sys.argv) > 1 else downloadTable()
    groups = readGroups(tablePath)
    reviewCount = sum(eachGroup["count"] for eachGroup in groups)
    averageRecall = (
        sum(eachGroup["recall"] * eachGroup["count"] for eachGroup in groups)
        / reviewCount
    )

    fsrsPredictions = [predictFSRS(eachGroup) for eachGroup in groups]
    leitnerBoxes = [leitnerBox(eachGroup["results"]) for eachGroup in groups]
    leitnerScores = {
        eachScale: score(groups, predictLeitner(groups, leitnerBoxes, eachScale))
        for eachScale in LEITNER_SCALES
    }
    bestScale = min(leitnerScores, key=lambda eachScale: leitnerScores[eachScale][0])

    print(
        f"MaiMemo: {reviewCount:,} reviews in {len(groups):,} groups "
        "(Ye, Su and Cao, KDD 2022)\n"
    )
    print(f"{'Scheduler':<44}{'Log loss':>9}{'RMSE':>8}")
    rows = [
        ("FSRS-6, default parameters (version 0.2.0)", score(groups, fsrsPredictions)),
        ("Leitner boxes, 1/2/4/7/14 days (0.1.x)", leitnerScores[1.0]),
        (f"Leitner boxes, waits x{bestScale:.2f} (best fit)", leitnerScores[bestScale]),
        (
            f"Same guess for every word ({averageRecall:.1%})",
            score(groups, [averageRecall] * len(groups)),
        ),
    ]

    for eachName, (eachLogLoss, eachRMSE) in rows:
        print(f"{eachName:<44}{eachLogLoss:>9.4f}{eachRMSE:>8.4f}")

    print(
        "\nLower is better. The best-fit scale and the same guess are fitted on this "
        "data; FSRS is not."
    )


def downloadTable() -> Path:
    """
    Download and unpack the MaiMemo table into DATA_FOLDER, unless it is already there.

    Returns:
        Path: The path of the .tsv file.
    Raises:
        SystemExit: When the download is not the expected file, or it cannot be
        unpacked (py7zr is not installed and tar cannot read .7z files).
    """

    tablePath = DATA_FOLDER / TABLE_NAME

    if tablePath.exists():
        return tablePath

    DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    archivePath = DATA_FOLDER / ARCHIVE_NAME
    print(f"Downloading {DATA_URL} ...")

    with urllib.request.urlopen(DATA_URL, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
        archivePath.write_bytes(response.read())

    if hashlib.md5(archivePath.read_bytes()).hexdigest() != ARCHIVE_MD5:
        archivePath.unlink()
        raise SystemExit("The download is not the expected file; try again later.")

    try:
        import py7zr
    except ImportError:
        # tar is bsdtar on Windows 10+ and macOS, which reads .7z files.
        finished = subprocess.run(
            ["tar", "-xf", str(archivePath), "-C", str(DATA_FOLDER)], timeout=300
        )
        if finished.returncode != 0:
            raise SystemExit(
                f"Could not unpack {archivePath}. Run pip install py7zr, or unpack it "
                f"with 7-Zip into {DATA_FOLDER}."
            )
    else:
        with py7zr.SevenZipFile(archivePath) as archive:
            archive.extractall(DATA_FOLDER)

    return tablePath


def readGroups(tablePath: Path) -> list[dict]:
    """
    Read the MaiMemo table.

    Parameters:
        Mandatory:
            - tablePath (Path): The .tsv file, with the columns t_history (days between
              reviews, the first is 0), r_history (1 = recalled, 0 = forgotten),
              delta_t (days until the next review), p_recall (share of learners who
              recalled the word then) and total_cnt (number of learners).
    Returns:
        list[dict]: One dict per row: {"gaps": list[int], "results": list[bool],
        "delay": int, "recall": float, "count": int}.
    """

    with open(tablePath, encoding="utf-8", newline="") as tableFile:
        return [
            {
                "gaps": [int(eachGap) for eachGap in eachRow["t_history"].split(",")],
                "results": [
                    eachResult == "1" for eachResult in eachRow["r_history"].split(",")
                ],
                "delay": int(eachRow["delta_t"]),
                "recall": float(eachRow["p_recall"]),
                "count": int(eachRow["total_cnt"]),
            }
            for eachRow in csv.DictReader(tableFile, delimiter="\t")
        ]


def predictFSRS(group: dict) -> float:
    """
    Replay one history through FSRS and predict the chance of recall at the next review.

    Parameters:
        Mandatory:
            - group (dict): One row from readGroups.
    Returns:
        float: The predicted chance of recall.
    """

    stability, difficulty = 0.0, 0.0

    for eachGap, eachResult in zip(group["gaps"], group["results"]):
        stability, difficulty = fsrsScheduler.reviewState(
            stability, difficulty, eachGap, eachResult
        )

    return fsrsScheduler.recallProbability(stability, group["delay"])


def leitnerBox(results: list[bool]) -> int:
    """
    The Leitner box after a history of answers, as in version 0.1.x: a right answer
    moves the card up one box (at most 5), a wrong one back to box 1.

    Parameters:
        Mandatory:
            - results (list[bool]): The answers, oldest first.
    Returns:
        int: The box from 1 to 5.
    """

    box = fsrsScheduler.MIN_BOX

    for eachResult in results:
        if eachResult:
            box = min(box + 1, fsrsScheduler.MAX_BOX)
        else:
            box = fsrsScheduler.MIN_BOX

    return box


def predictLeitner(groups: list[dict], boxes: list[int], scale: float) -> list[float]:
    """
    Predict recall with the Leitner boxes, taking the wait of each box (times a scale)
    as the day recall falls to 90%, on the same forgetting curve as FSRS.

    Parameters:
        Mandatory:
            - groups (list[dict]): The rows from readGroups.
            - boxes (list[int]): The box of each row (see leitnerBox).
            - scale (float): How much longer than the box's wait the word is
              remembered; 1 means exactly the wait.
    Returns:
        list[float]: The predicted chance of recall of each row.
    """

    return [
        fsrsScheduler.recallProbability(
            scale * fsrsScheduler.LEITNER_INTERVAL_DAYS[eachBox], eachGroup["delay"]
        )
        for eachGroup, eachBox in zip(groups, boxes)
    ]


def score(groups: list[dict], predictions: list[float]) -> tuple[float, float]:
    """
    Measure predictions against what the learners did, weighting each row by its
    number of learners.

    Parameters:
        Mandatory:
            - groups (list[dict]): The rows from readGroups.
            - predictions (list[float]): The predicted chance of recall of each row.
    Returns:
        tuple[float, float]: The log loss (how surprised the model is by the answers)
        and the root-mean-square error of the predicted share of recalls.
    """

    totalLoss = 0.0
    totalSquaredError = 0.0
    totalCount = 0

    for eachGroup, eachPrediction in zip(groups, predictions):
        prediction = min(max(eachPrediction, PROBABILITY_LIMIT), 1 - PROBABILITY_LIMIT)
        recall = eachGroup["recall"]
        count = eachGroup["count"]
        totalLoss -= count * (
            recall * math.log(prediction) + (1 - recall) * math.log(1 - prediction)
        )
        totalSquaredError += count * (recall - prediction) ** 2
        totalCount += count

    return totalLoss / totalCount, math.sqrt(totalSquaredError / totalCount)


if __name__ == "__main__":
    main()
