<div align="center">

<img src="https://raw.githubusercontent.com/ShingWong08/word-flashcard-vocab-learner/main/docs/images/readme/icon.svg" alt="Word Flashcard Vocab Learner" width="160">

# Word Flashcard Vocab Learner

A terminal app that turns your own notes into English flashcards. It picks the B2–C2 words of a passage by
their CEFR level, adds meanings, examples and Traditional Chinese translations, and plans every review with
FSRS, an adaptive spaced-repetition scheduler. Written for Hong Kong secondary school students.

**English** · [繁體中文](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/README_zh_Hant.md)

[![PyPI](https://img.shields.io/badge/PyPI-FF8FC4?style=for-the-badge)](https://pypi.org/project/word-flashcard-vocab-learner/)
[![Website](https://img.shields.io/badge/Website-7CC4FF?style=for-the-badge)](https://chaus9587-vocab-learner-demo-page.netlify.app/)
[![MIT License](https://img.shields.io/badge/MIT%20License-FFD166?style=for-the-badge)](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python%203.10%2B-7BE0B0?style=for-the-badge)](#download)

[Download](#download) · [Usage](#usage) · [Build from source](#build-from-source) · [Demo notebook](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/tests/demo.ipynb)

</div>

## Features

- **Notes in, word list out.** Import a text, CSV, PDF, Word, Excel or HTML file, or a photo of a page. From a
  passage, the app keeps the B2–C2 words and phrases in their base form, chosen by the companion package
  [vocabulary-scanner](https://github.com/ShingWong08/vocabulary_scanner), so the app and the scanner pick the
  same words. On the scanner's sample text that is 46 words; version 0.1 picked 72, including `growth`, `new`
  and `markets`. A word list keeps every word on it.
- **Reviews that adapt to each word.** FSRS-6 learns how long you remember each card: easy words come back after
  weeks, hard ones within days. On 193 million real reviews it predicted what learners remembered far better
  than the fixed 1, 2, 4, 7 and 14-day boxes of version 0.1 (see [the test](#how-reviews-are-scheduled)).
- **Five review modes**: Meaning, Spelling, Listening, Speaking, and Sentence with feedback from an AI tutor.
- **Works without API keys.** Look-ups use the free [Free Dictionary API](https://freedictionaryapi.com/). An LLM
  key adds Chinese translations and sentence feedback; an ElevenLabs key adds pronunciation and the Listening
  and Speaking modes.
- **One folder for everything.** The deck, its backup and the translation and audio caches live in
  `~/.word_flashcard`, whichever folder you start the app from. The deck is a JSON file you can edit by hand:
  wrong values are repaired when it loads.
- **Export to CSV** for Excel, Google Sheets, Quizlet or Anki, with the Chinese intact.
- **Open source**, licensed under MIT.

## Download

Releases are on [PyPI](https://pypi.org/project/word-flashcard-vocab-learner/). Install the app, then start it
with `word-flashcard`:

```powershell
pip install word-flashcard-vocab-learner
```

Optional features come in groups. Combine them with a comma, for example
`pip install "word-flashcard-vocab-learner[cefr,speech]"`.

| Command | Adds |
| --- | --- |
| `pip install word-flashcard-vocab-learner` | Look-ups, the deck, Meaning and Spelling reviews, `.txt` / `.md` / `.csv` / `.tsv` import, CSV export |
| `pip install "word-flashcard-vocab-learner[cefr]"` | PDF, Word (`.docx`), Excel (`.xlsx`) and HTML import, and B2–C2 words picked by CEFR level |
| `pip install "word-flashcard-vocab-learner[ocr]"` | Everything in `[cefr]`, plus photos, scans and scanned PDF pages |
| `pip install "word-flashcard-vocab-learner[speech]"` | Pronunciation, and the Listening and Speaking modes |

> [!NOTE]
> If the `word-flashcard` command is not found (for example after `pip install --user` on JupyterHub), run
> `python -m word_flashcard_vocab_learner` instead.

| Requirement | Why |
| --- | --- |
| Python 3.10 or later | The code uses `X \| None` type hints, which need 3.10. |
| Internet | Dictionary look-ups, and the LLM and ElevenLabs features. |
| [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html), for `[ocr]` | Reads photos and scans. Windows: the [UB Mannheim installer](https://github.com/UB-Mannheim/tesseract/wiki). macOS: `brew install tesseract`. Ubuntu or Debian: `sudo apt install tesseract-ocr`. JupyterHub, or any computer without admin rights: `conda install -c conda-forge tesseract`. |
| PortAudio and [ffmpeg](https://ffmpeg.org/), for `[speech]` | Recording from the microphone, and playing audio with `ffplay`. |

**Upgrading from 0.1**

Run `pip install -U word-flashcard-vocab-learner`. Your deck moves to FSRS the first time it loads: each card
starts from how long its old box waited (box 3 = 4 days) and keeps its review date. Version 0.1 left
`translation_cache/`, `audio_cache/` and `recording/` folders where you started it; 0.2 no longer uses them, so
delete them, or move `translation_cache/zh-TW.json` into `~/.word_flashcard/translation_cache/` to keep the
saved translations.

## Usage

```powershell
word-flashcard
```

```
─── Main menu ──────────────────────────────────────────────

  1. Look up and add words
  2. Review cards  (5 due)
  3. Import words from a file (PDF, Word, scan, text)
  4. View my deck
  5. Progress
  6. Export deck to CSV
  7. Remove words
  8. Edit a card
  9. Practise one word

  c. Clear the screen
  q. Quit
```

**Look up and add words.** Type a word to see its definitions and examples, then press `y` to add it.

**Review the cards due today**, 20 at a time. A card you get wrong comes back once more at the end of the
session. When nothing is due, you can practise every card without changing its schedule.

| Mode | What you do | Needs |
| --- | --- | --- |
| Meaning | See the word, recall its meaning, then mark yourself | Nothing extra |
| Spelling | Read the definitions (word hidden), the translation and a hint, then type the word | Nothing extra |
| Listening | Hear the word, then type it | `[speech]` and `ELEVENLABS_API_KEY` |
| Speaking | Read the clues, then say the word into the microphone | `[speech]` and `ELEVENLABS_API_KEY` |
| Sentence | Write a sentence with the word; the AI tutor says if it is right and why | The `LLM_*` settings |

**Import words from a file.** Type the file's path or drag the file into the window. The app shows the words it
found in numbered columns, with their CEFR level when `[cefr]` is installed, and leaves out words already in
your deck. Press Enter to add them all, type numbers such as `1,3,5-8` to add some, or `n` for none.

| File | How it is read | Needs |
| --- | --- | --- |
| `.txt`, `.md` | As text | Nothing extra |
| `.csv`, `.tsv` | The first column for the words, plus a Chinese column if there is one | Nothing extra |
| `.pdf`, `.docx`, `.xlsx`, `.html` | Pages, paragraphs and table rows, by vocabulary-scanner | `[cefr]` |
| Scanned PDF pages, `.png`, `.jpg`, `.tif`, `.bmp`, `.gif`, `.webp` | Tesseract OCR | `[ocr]` and Tesseract |

A file where most lines are short, like `1. ambiguous - 含糊不清`, is a word list: the word at the start of each
line is taken, and title lines are skipped. Anything else is a passage: with `[cefr]`, the app keeps the words
and phrases from B2 to C2 in their base form (`assumptions` becomes `assumption`), exactly as
`vocab-scanner` would. The first import downloads the WordNet data once, which also matches irregular forms
(`ran` as `run`). Without `[cefr]`, it keeps the words that are not on its list of very common words, and skips
names. With the AI tutor set up, you can ask it to pick the most useful words instead.

**Other screens.** *View my deck* lists every card with its box, next review date, score and translation, 30 to
a page. *Progress* shows the cards due, your accuracy, the cards in each box and the words you get wrong most.
*Export deck to CSV* writes a file that opens in Excel with the Chinese intact. *Edit a card* changes the
spelling, translation or meaning. *Practise one word* reviews one card now, whatever its date.

**Remove words** by typing what to remove. The app shows the cards first and waits for `y`; `u` undoes the last
removal, and the deck is copied to `deck.backup.json` before each one.

| Type | Removes |
| --- | --- |
| `banana, accept` | Those words |
| `1,3,5-8` | Those numbers from the list |
| `amb*` | Words that start with `amb` (`*` = any letters, `?` = one letter) |
| `box 1` | Every card in box 1 (`box 5` or `mastered` = the words you know well) |
| `all` | Every word, after you type `delete all` |

**Settings.** Put a `.env` file in the folder you start the app from, or in any folder above it, with the
settings you need. [`.env.example`](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/.env.example)
lists them all. Never commit `.env`.

| Variable | Used for |
| --- | --- |
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_TOP_P`, `LLM_MAX_TOKENS` | Chinese translations, Sentence mode and picking words with AI. Any OpenAI-compatible API works, for example `https://integrate.api.nvidia.com/v1`. The tutor stays off until all five are set, and the start menu lists the missing ones. |
| `LLM_SYSTEM_MESSAGE`, `LLM_TEMPERATURE`, `LLM_REASONING_EFFORT`, `LLM_TIMEOUT` | Only used when you call `connectGenAI` or `connectGenAIRequest` from your own code; the tutor does not need them. |
| `ELEVENLABS_API_KEY` | Pronunciation, Listening and Speaking modes. |
| `WORD_FLASHCARD_DECK` | Where the deck is saved. Default: `~/.word_flashcard/deck.json`. |
| `TESSERACT_CMD` | The full path of `tesseract.exe`, if Tesseract is not on `PATH` or in `C:\Program Files\Tesseract-OCR`. |

### How reviews are scheduled

Every card has a **stability**: the number of days after which you would still remember it 9 times out of 10.
A right answer makes it grow, more for an easy word and more when the review came late; a wrong answer makes it
small again and marks the word as harder. The next review comes after about that many days (1 to 365). This is
FSRS-6 with its published default parameters, in
[`fsrsScheduler.py`](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/src/word_flashcard_vocab_learner/fsrsScheduler.py);
its stability and difficulty updates give the same numbers as the
[py-fsrs](https://github.com/open-spaced-repetition/py-fsrs) library. Two words answered right on every due
day, one of them wrong the first time, show the difference:

| Word | FSRS waits | Fixed boxes (0.1) |
| --- | --- | --- |
| Right 4 times | 2, 11, 46, 163 days | 2, 4, 7, 14 days |
| Wrong, then right 3 times | 1, 2, 6, 17 days | 1, 2, 4, 7 days |

To check that this is better, `benchmark/compareSchedulers.py` replays the open MaiMemo dataset: 193,406,048
reviews of English words by Chinese-speaking learners. Both schedulers predict whether each word was
remembered at its next review, on the same forgetting curve. Lower is better:

| Scheduler | Log loss | RMSE |
| --- | --- | --- |
| **FSRS-6, default parameters (0.2)** | **0.518** | **0.107** |
| Fixed boxes, 1/2/4/7/14 days (0.1) | 0.626 | 0.202 |
| Fixed boxes, waits ×0.25, fitted to this data | 0.567 | 0.171 |
| The same guess, 76.3 %, for every word | 0.548 | 0.147 |

The fixed boxes do worse than guessing 76 % for every word, even with their waits fitted to the data. FSRS,
which was not fitted to it, almost halves their error (RMSE). It is still a little optimistic for these
learners (83 % predicted against 76 % remembered on average). A better prediction lets each review come just before a
word would be forgotten, rather than too early (a wasted review) or too late.

The progress screen sorts the cards into 5 boxes by stability: under 2 days, 2–3, 4–6, 7–13, and 14 days or
more (box 5, mastered).

**Files the app creates**

| Path | Contents |
| --- | --- |
| `~/.word_flashcard/deck.json` | Your cards and their review state |
| `~/.word_flashcard/deck.backup.json` | The deck just before the last removal |
| `~/.word_flashcard/translation_cache/zh-TW.json` | Saved translations, so each word is translated once |
| `~/.word_flashcard/audio_cache/words/` | Saved pronunciations, so each word is generated once |
| The system's temporary folder | Microphone recordings, deleted after they are transcribed |

If the deck file cannot be read at all while the app is running, it is copied to `deck.json.damaged` before the
deck in memory is saved over it. If it cannot be written, the app tells you and carries on.

## Build from source

You need Python 3.10 or later and Git.

```powershell
git clone https://github.com/ShingWong08/word-flashcard-vocab-learner.git
cd word-flashcard-vocab-learner
python -m venv env
.\env\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

On macOS and Linux, activate with `source env/bin/activate`. `[dev]` installs pytest and vocabulary-scanner, so
the CEFR import is tested too. The tests never call the real APIs, never download WordNet and never touch your
deck.

| Task | Output |
| --- | --- |
| `pytest` | Runs every test in `tests/` |
| `pip install black`, then `black src tests benchmark` | Formats the code (line length 88, Python 3.10 syntax) |
| `python benchmark/compareSchedulers.py` | The scheduler comparison above. Downloads the data (593 KB) into `benchmark/data/` the first time |
| `jupyter lab tests/demo.ipynb` | The demo notebook, which shows every part of the package step by step (needs `pip install jupyterlab`) |
| `pip install flit`, then `flit build` | The wheel and source archive in `dist/` |

The package is in `src/word_flashcard_vocab_learner/`:

| Module | Purpose |
| --- | --- |
| `__init__.py` | The command-line app and its main menu |
| `flashCard.py`, `cardDeck.py` | The `Card` data class; loading, saving, backing up and finding cards |
| `fsrsScheduler.py` | FSRS-6: stability, difficulty, review dates and boxes |
| `reviewCards.py` | Review sessions and answer checking |
| `importVocabulary.py` | Reading files and finding the vocabulary in them |
| `exportDeckToCSV.py`, `removeWords.py`, `showProgress.py` | The export, remove and progress screens |
| `genAITutor.py`, `connectGenAI.py`, `connectGenAIRequest.py` | Translations, sentence feedback and picking words with an LLM |
| `speechHelper.py`, `textToSpeech.py`, `speechToText.py` | Pronunciation and spoken answers with ElevenLabs |
| `connectFreeDictionaryAPI.py` | Dictionary look-ups |
| `terminalDisplay.py`, `userInput.py`, `chatColor.py` | Screen layout, prompts and colours |

## Support

Bugs and feature requests go to
[GitHub Issues](https://github.com/ShingWong08/word-flashcard-vocab-learner/issues). Say which version you have
(`pip show word-flashcard-vocab-learner`) and paste what the app printed.

<a href="https://star-history.com/#ShingWong08/word-flashcard-vocab-learner&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=ShingWong08/word-flashcard-vocab-learner&type=Date&theme=dark">
    <img alt="Star history" src="https://api.star-history.com/svg?repos=ShingWong08/word-flashcard-vocab-learner&type=Date" width="640">
  </picture>
</a>

## License

Word Flashcard Vocab Learner is released under the
[MIT License](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/LICENSE). The CEFR word
lists come with vocabulary-scanner, under their own licenses. The benchmark downloads the MaiMemo dataset
(Ye, Su and Cao, KDD 2022, [doi:10.7910/DVN/VAGUL0](https://doi.org/10.7910/DVN/VAGUL0), CC BY-NC 4.0), which is
not part of the package.
