import sys

import pytest

from word_flashcard_vocab_learner import cardDeck, genAITutor, importVocabulary
from word_flashcard_vocab_learner import connectFreeDictionaryAPI as dictionary
from word_flashcard_vocab_learner.flashCard import Card


def makePDF(path, pageTexts):
    """
    Write a small but real PDF. Each item of pageTexts is one page; "" makes a page
    without text (like a scanned page). Each line of a page's text becomes one line in
    the PDF.
    """

    pageCount = len(pageTexts)
    kids = " ".join(f"{4 + 2 * index} 0 R" for index in range(pageCount))

    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {pageCount} >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    for index, eachText in enumerate(pageTexts):
        contentNumber = 5 + 2 * index
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {contentNumber} 0 R >>"
        )

        if eachText == "":
            stream = ""
        else:
            lines = " Tj T* ".join(
                f"({eachLine})" for eachLine in eachText.splitlines()
            )
            stream = f"BT /F1 12 Tf 14 TL 72 720 Td {lines} Tj ET"

        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")

    output = b"%PDF-1.4\n"
    offsets = []

    for number, eachObject in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n{eachObject}\nendobj\n".encode("latin-1")

    xrefStart = len(output)
    output += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1")
    for eachOffset in offsets:
        output += f"{eachOffset:010d} 00000 n \n".encode("latin-1")
    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xrefStart}\n%%EOF\n"
    )
    output += trailer.encode("latin-1")

    path.write_bytes(output)


@pytest.fixture
def withoutScanner(monkeypatch):
    """
    Act as if vocabulary-scanner (the optional [cefr] extra) is not installed: no
    document reading, and passages fall back to the common-word picker.
    """

    monkeypatch.setattr(importVocabulary, "loadCEFRDictionary", lambda: None)
    monkeypatch.setitem(sys.modules, "vocabulary_scanner.extractText", None)


# ---------- Reading files ----------


def testCleanPathRemovesQuotes(tmp_path):
    assert importVocabulary.cleanPath(f'  "{tmp_path}"  ') == str(tmp_path)
    assert importVocabulary.cleanPath("'notes.txt'") == "notes.txt"


def testReadTextFileWithByteOrderMark(tmp_path):
    path = tmp_path / "words.txt"
    path.write_text("ambiguous\n含糊", encoding="utf-8-sig")

    assert importVocabulary.readTextFromFile(str(path)) == "ambiguous\n含糊"


def testReadCsvTakesFirstColumnEvenWithLineBreaksInCells(tmp_path):
    path = tmp_path / "deck.csv"
    path.write_text(
        'Word,Definitions\ncat,"1. a pet\n2. a person"\ndog,a pet\n', encoding="utf-8"
    )

    text = importVocabulary.readTextFromFile(str(path))

    assert text == "Word\ncat\ndog"
    assert importVocabulary.extractWords(text) == ["cat", "dog"]


def testReadPdf(tmp_path):
    pytest.importorskip("vocabulary_scanner")
    path = tmp_path / "notes.pdf"
    makePDF(
        path, ["ambiguous - unclear\nreluctant - not willing", "hypothesis - an idea"]
    )

    text = importVocabulary.readTextFromFile(str(path))

    assert importVocabulary.extractWords(text) == [
        "ambiguous",
        "reluctant",
        "hypothesis",
    ]


def testScannedPdfNeedsOcr(tmp_path, monkeypatch):
    tesseractOCR = pytest.importorskip("vocabulary_scanner.tesseractOCR")
    path = tmp_path / "scan.pdf"
    makePDF(path, [""])
    monkeypatch.setattr(tesseractOCR, "isOCRAvailable", lambda: False)

    with pytest.raises(importVocabulary.FileImportError, match="looks scanned"):
        importVocabulary.readTextFromFile(str(path))


def testScannedPdfPagesAreReadWithOcr(tmp_path, monkeypatch):
    tesseractOCR = pytest.importorskip("vocabulary_scanner.tesseractOCR")
    path = tmp_path / "mixed.pdf"
    makePDF(path, ["ambiguous - unclear", ""])

    readPages = []

    def fakeOCRPages(pdfPath, pageIndexes, dpi):
        readPages.extend(pageIndexes)
        return ["reluctant - not willing"] * len(pageIndexes)

    monkeypatch.setattr(tesseractOCR, "isOCRAvailable", lambda: True)
    monkeypatch.setattr(tesseractOCR, "ocrPDFPages", fakeOCRPages)

    text = importVocabulary.readTextFromFile(str(path))

    assert readPages == [1]
    assert importVocabulary.extractWords(text) == ["ambiguous", "reluctant"]


def testReadWordDocumentParagraphsAndTables(tmp_path):
    pytest.importorskip("vocabulary_scanner")
    docx = pytest.importorskip("docx")
    path = tmp_path / "words.docx"

    document = docx.Document()
    document.add_paragraph("ambiguous - unclear")
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "reluctant"
    table.rows[0].cells[1].text = "不情願"
    document.save(str(path))

    text = importVocabulary.readTextFromFile(str(path))

    assert importVocabulary.extractWords(text) == ["ambiguous", "reluctant"]


def testReadImageUsesOcr(tmp_path, monkeypatch):
    tesseractOCR = pytest.importorskip("vocabulary_scanner.tesseractOCR")
    path = tmp_path / "scan.png"
    path.write_bytes(b"")
    monkeypatch.setattr(tesseractOCR, "isOCRAvailable", lambda: True)
    monkeypatch.setattr(tesseractOCR, "ocrImage", lambda image: "ambiguous\nreluctant")

    assert importVocabulary.readTextFromFile(str(path)) == "ambiguous\nreluctant"


def testDocumentsWithoutTheScannerSayWhatToInstall(tmp_path, withoutScanner):
    notes = tmp_path / "notes.pdf"
    notes.write_bytes(b"x")
    with pytest.raises(importVocabulary.FileImportError, match=r"\[cefr\]"):
        importVocabulary.readTextFromFile(str(notes))

    music = tmp_path / "song.mp3"
    music.write_bytes(b"x")
    with pytest.raises(
        importVocabulary.FileImportError, match="Unsupported file type '.mp3'"
    ):
        importVocabulary.readTextFromFile(str(music))

    words = tmp_path / "words.txt"
    words.write_text("cat", encoding="utf-8")
    assert importVocabulary.readTextFromFile(str(words)) == "cat"


def testMissingAndUnsupportedFiles(tmp_path):
    pytest.importorskip("vocabulary_scanner")

    with pytest.raises(importVocabulary.FileImportError, match="not found"):
        importVocabulary.readTextFromFile(str(tmp_path / "nothing.pdf"))

    oldWordFile = tmp_path / "old.doc"
    oldWordFile.write_bytes(b"x")
    with pytest.raises(importVocabulary.FileImportError, match="save it as .docx"):
        importVocabulary.readTextFromFile(str(oldWordFile))

    music = tmp_path / "song.mp3"
    music.write_bytes(b"x")
    with pytest.raises(
        importVocabulary.FileImportError, match="Unsupported file type '.mp3'"
    ):
        importVocabulary.readTextFromFile(str(music))


# ---------- Finding words ----------


def testPassageWordsArePickedByCEFRLevel():
    pytest.importorskip("vocabulary_scanner")
    text = (
        "Scientists were reluctant to accept the hypothesis.\n"
        "Mary said the results were ambiguous, "
        "but other scientists disagreed with Mary."
    )

    # Only B2-C2, the same words vocabulary-scanner picks: not "accept" (A2) or
    # "disagree" (B1), and no names.
    assert importVocabulary.extractWords(text) == [
        "reluctant",
        "hypothesis",
        "ambiguous",
    ]


def testPassagePhrasesAndBaseFormsArePicked():
    pytest.importorskip("vocabulary_scanner")

    assert importVocabulary.extractWords("Climate change is a real concern.") == [
        "climate change"
    ]
    assert importVocabulary.extractWords(
        "Their assumptions were wrong, so the plan failed."
    ) == ["assumption"]


def testWordLevels():
    pytest.importorskip("vocabulary_scanner")

    assert importVocabulary.wordLevels(["ambiguous", "climate change", "qwzx"]) == {
        "ambiguous": "B2",
        "climate change": "B2",
    }


def testWordLevelsWithoutScanner(withoutScanner):
    assert importVocabulary.wordLevels(["ambiguous"]) == {}


@pytest.mark.parametrize(
    "line, expected",
    [
        ("ambiguous", "ambiguous"),
        ("1. ambiguous - unclear", "ambiguous"),
        ("2) reluctant: not willing", "reluctant"),
        ("• ice cream (n.) 雪糕", "ice cream"),
        ("banana 香蕉", "banana"),
        ("well-known - famous", "well-known"),
        ("ambiguous adj. unclear", "ambiguous"),
        ("3、hypothesis，假設", "hypothesis"),
        ("香蕉", None),
        ("", None),
    ],
)
def testWordFromListLine(line, expected):
    assert importVocabulary.wordFromListLine(line) == expected


def testWordListSkipsHeadingLines():
    text = "Unit 3 vocabulary\nWord list\nWord\nunit - 單元\nreluctant - not willing\n"
    assert importVocabulary.extractWords(text) == ["unit", "reluctant"]


@pytest.mark.parametrize(
    "word, expected",
    [
        ("showed", True),
        ("making", True),
        ("stopped", True),
        ("earlier", True),
        ("friends", True),
        ("reluctant", False),
        ("experiments", False),
        ("research", False),
    ],
)
def testIsCommonWord(word, expected):
    assert importVocabulary.isCommonWord(word) is expected


def testWordListIsDetected():
    assert importVocabulary.looksLikeWordList("cat\ndog - 狗\n3. bird\n") is True
    assert (
        importVocabulary.looksLikeWordList(
            "This is a long sentence about many things.\nAnd another long one here."
        )
        is False
    )


def testMarkdownFrontMatterAndLinksDoNotHideTheWords(withoutScanner):
    text = (
        "---\n"
        "title: test\n"
        "---\n"
        "\n"
        "Visit https://example.com or www.test.org for more.\n"
        "The seminar discussed sustainability.\n"
    )

    assert importVocabulary.looksLikeWordList(text) is False
    assert importVocabulary.extractWords(text) == [
        "visit",
        "seminar",
        "discussed",
        "sustainability",
    ]


def testNoteLinesAreProseNotAWordList(withoutScanner):
    text = (
        "Note: the seminar discussed sustainability.\n"
        "Example: biodiversity matters.\n"
        "Deforestation is a problem.\n"
    )

    assert importVocabulary.looksLikeWordList(text) is False
    assert importVocabulary.extractWords(text) == [
        "seminar",
        "discussed",
        "sustainability",
        "biodiversity",
        "matters",
        "deforestation",
    ]


def testLinksAndEmailsLeaveNoWordFragments(withoutScanner):
    text = (
        "Visit https://example.com today.\n"
        "Read www.test.org daily.\n"
        "Email me at a@b.com please.\n"
    )

    assert importVocabulary.extractWords(text) == ["visit", "daily", "email"]


def testShortWordsComeFromAPassage(withoutScanner):
    assert importVocabulary.extractWords("The cat sat on the mat with a dog.") == [
        "cat",
        "sat",
        "mat",
        "dog",
    ]


def testContractionsDoNotLeaveWordStems(withoutScanner):
    assert importVocabulary.extractWords(
        "I couldn't visit the museum; she isn't well."
    ) == ["visit", "museum"]


def testWordListWithMeaningsIsStillAList():
    assert importVocabulary.extractWords("cat - 狗\nmat - 垫子\n3. dog\n") == [
        "cat",
        "mat",
        "dog",
    ]


def testCleanTextRemovesFrontMatterLinksAndEmails():
    text = (
        "\ufeff---\ntitle: test\n---\n\nSee https://example.com or mail me at a@b.com\n"
    )

    cleaned = importVocabulary.cleanText(text)

    assert "title" not in cleaned
    assert "https" not in cleaned
    assert "@" not in cleaned
    assert "See" in cleaned


def testWordsFromPassageSkipsCommonWordsAndNames(withoutScanner):
    text = (
        "Scientists were reluctant to accept the hypothesis.\n"
        "Mary said the results were ambiguous, "
        "but other scientists disagreed with Mary."
    )

    assert importVocabulary.extractWords(text) == [
        "scientists",
        "reluctant",
        "accept",
        "hypothesis",
        "results",
        "ambiguous",
        "disagreed",
    ]


def testWordsFromPassageJoinsWordsSplitAcrossLines():
    assert "vocabulary" in importVocabulary.wordsFromPassage(
        "You need a large vocab-\nulary to read this book quickly."
    )


def testRemovePlurals():
    assert importVocabulary.removePlurals(
        ["cat", "cats", "story", "stories", "box", "boxes", "news"]
    ) == ["cat", "story", "box", "news"]


def testRemoveKnownWords():
    cards = [Card("Cat", ["a pet"])]
    assert importVocabulary.removeKnownWords(["cat", "dog"], cards) == ["dog"]


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("", [0, 1, 2, 3, 4]),
        ("all", [0, 1, 2, 3, 4]),
        ("n", []),
        ("1,3", [0, 2]),
        ("2-4", [1, 2, 3]),
        ("5 1 1", [4, 0]),
        ("4-2", [1, 2, 3]),
        ("6", None),
        ("0", None),
        ("abc", None),
    ],
)
def testParseSelection(answer, expected):
    assert importVocabulary.parseSelection(answer, 5) == expected


# ---------- Adding words ----------


def testAddWordsSkipsUnknownAndDuplicateWords(monkeypatch, tmp_path, capsys):
    def fakeGetWordDefinition(word):
        if word == "qwzx":
            return {"word": word, "definitions": [], "examples": []}
        return {
            "word": word.lower(),
            "definitions": [f"meaning of {word}"],
            "examples": [[]],
        }

    monkeypatch.setattr(dictionary, "getWordDefinition", fakeGetWordDefinition)
    cards = [Card("cat", ["a pet"])]
    path = str(tmp_path / "deck.json")

    summary = importVocabulary.addWords(["ambiguous", "qwzx", "CAT"], cards, path)

    out = capsys.readouterr().out
    assert summary == {"added": 1, "skipped": 2}
    assert "not found in the dictionary" in out
    assert "already in your deck" in out
    assert [eachCard.word for eachCard in cardDeck.loadDeck(path)] == [
        "cat",
        "ambiguous",
    ]


def testAddWordsTranslatesNewWordsInOneBatch(monkeypatch, tmp_path, enableAI):
    monkeypatch.setattr(
        dictionary,
        "getWordDefinition",
        lambda word: {
            "word": word,
            "definitions": [f"{word} meaning"],
            "examples": [[]],
        },
    )
    batches = []

    def fakeTranslateWords(pairs):
        batches.append(pairs)
        return {"ambiguous": "含糊不清"}

    monkeypatch.setattr(genAITutor, "translateWords", fakeTranslateWords)
    cards = [Card("cat", ["a pet"])]

    summary = importVocabulary.addWords(
        ["ambiguous", "reluctant", "cat"],
        cards,
        str(tmp_path / "deck.json"),
        translations={"reluctant": "不情願"},
    )

    # One call, without the word that has a CSV translation or is already known.
    assert batches == [[("ambiguous", "ambiguous meaning")]]
    assert summary == {"added": 2, "skipped": 1}
    assert {eachCard.word: eachCard.translation for eachCard in cards} == {
        "cat": "",
        "ambiguous": "含糊不清",
        "reluctant": "不情願",
    }


def testAddWordsLooksUpWordsAtTheSameTime(monkeypatch, tmp_path):
    import threading

    # Every lookup waits until 3 lookups are running: one after another, this would
    # time out.
    barrier = threading.Barrier(3, timeout=5)

    def fakeGetWordDefinition(word):
        barrier.wait()
        return {"word": word, "definitions": ["x"], "examples": [[]]}

    monkeypatch.setattr(dictionary, "getWordDefinition", fakeGetWordDefinition)
    cards = []

    summary = importVocabulary.addWords(
        ["one", "two", "three"], cards, str(tmp_path / "deck.json")
    )

    assert summary == {"added": 3, "skipped": 0}
    # The cards keep the order of the list, not the order the lookups finished in.
    assert [eachCard.word for eachCard in cards] == ["one", "two", "three"]


def testAddWordsKeepsNothingWhenTheDeckCannotBeSaved(
    monkeypatch, tmp_path, makeDeckFolderReadOnly, capsys
):
    monkeypatch.setattr(
        dictionary,
        "getWordDefinition",
        lambda word: {"word": word, "definitions": ["x"], "examples": [[]]},
    )
    makeDeckFolderReadOnly()
    cards = [Card("cat", ["a pet"])]

    summary = importVocabulary.addWords(
        ["dog", "bird"], cards, str(tmp_path / "deck.json")
    )

    assert summary == {"added": 0, "skipped": 2}
    assert [eachCard.word for eachCard in cards] == ["cat"]
    assert "cannot be written" in capsys.readouterr().out


def testRunImportLetsAiPickWordsFromAPassage(
    monkeypatch, tmp_path, typeAnswers, capsys, enableAI
):
    passage = tmp_path / "article.txt"
    passage.write_text(
        "The ending of the story was ambiguous, and many readers were reluctant "
        "to guess what happened next.",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        genAITutor, "pickVocabulary", lambda text: ["ambiguous", "reluctant"]
    )
    monkeypatch.setattr(genAITutor, "translateWords", lambda pairs: {})
    monkeypatch.setattr(
        dictionary,
        "getWordDefinition",
        lambda word: {"word": word, "definitions": ["x"], "examples": [[]]},
    )

    cards = []
    typeAnswers([str(passage), "y", "2"])

    importVocabulary.importVocabulary(cards, str(tmp_path / "deck.json"))

    assert [eachCard.word for eachCard in cards] == ["reluctant"]
    assert "Added 1, skipped 0." in capsys.readouterr().out


def testRunImportShowsTheCEFRLevelOfPassageWords(
    monkeypatch, tmp_path, typeAnswers, capsys
):
    pytest.importorskip("vocabulary_scanner")
    passage = tmp_path / "article.txt"
    passage.write_text(
        "The ending of the story was ambiguous, and many readers were reluctant "
        "to guess what happened next.",
        encoding="utf-8",
    )
    typeAnswers([str(passage), "n"])

    importVocabulary.importVocabulary([], str(tmp_path / "deck.json"))

    out = capsys.readouterr().out
    assert "1. ambiguous (B2)" in out
    assert "2. reluctant (B2)" in out
    assert "3." not in out
    assert "No words added." in out


def testRunImportReportsFileErrors(tmp_path, typeAnswers, capsys):
    typeAnswers([str(tmp_path / "missing.pdf")])

    importVocabulary.importVocabulary([], str(tmp_path / "deck.json"))

    assert "File not found" in capsys.readouterr().out


def testRunImportWhenAllWordsAreKnown(tmp_path, typeAnswers, capsys):
    wordList = tmp_path / "words.txt"
    wordList.write_text("cat\n", encoding="utf-8")
    typeAnswers([str(wordList)])

    importVocabulary.importVocabulary(
        [Card("cat", ["a pet"])], str(tmp_path / "deck.json")
    )

    assert "already in your deck" in capsys.readouterr().out


def testReadCsvTranslationsUsesTheChineseColumn(tmp_path):
    from word_flashcard_vocab_learner import exportDeckToCSV

    path = tmp_path / "deck.csv"
    exportDeckToCSV.exportDeckToCSV(
        [
            Card(
                "cat", ["a pet"], [["My cat is asleep."]], "貓", nextReview="2026-12-01"
            )
        ],
        str(path),
    )

    translations = importVocabulary.readCSVTranslations(str(path), ",")

    assert translations == {"cat": "貓"}


def testReadCsvTranslationsWithoutATranslationColumn(tmp_path):
    path = tmp_path / "words.csv"
    path.write_text("Word\ncat\ndog\n", encoding="utf-8")

    assert importVocabulary.readCSVTranslations(str(path), ",") == {}


def testImportFillsTheChineseColumnFromTheUsersCsv(
    tmp_path, typeAnswers, capsys, monkeypatch
):
    from word_flashcard_vocab_learner import exportDeckToCSV

    csvPath = tmp_path / "my-words.csv"
    exportDeckToCSV.exportDeckToCSV(
        [Card("cat", ["a pet"], [["My cat is asleep."]], "貓")],
        str(csvPath),
    )
    monkeypatch.setattr(
        dictionary,
        "getWordDefinition",
        lambda word: {"word": word, "definitions": ["a pet"], "examples": [[]]},
    )

    cards = []
    typeAnswers([str(csvPath), "y", ""])

    importVocabulary.importVocabulary(cards, str(tmp_path / "deck.json"))

    assert "Added 1, skipped 0." in capsys.readouterr().out
    assert cards[0].word == "cat"
    assert cards[0].translation == "貓"


def testReadCsvTranslationsWithoutAHeaderRow(tmp_path):
    path = tmp_path / "words.csv"
    path.write_text("cat,貓\ndog,狗\n", encoding="utf-8")

    assert importVocabulary.readCSVTranslations(str(path), ",") == {
        "cat": "貓",
        "dog": "狗",
    }


def testReadCsvTranslationsIgnoresAnEnglishSecondColumn(tmp_path):
    path = tmp_path / "words.csv"
    path.write_text("cat,a small pet\ndog,a pet that barks\n", encoding="utf-8")

    assert importVocabulary.readCSVTranslations(str(path), ",") == {}
