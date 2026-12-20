<div align="center">

<img src="https://raw.githubusercontent.com/ShingWong08/word-flashcard-vocab-learner/main/docs/images/readme/icon.svg" alt="Word Flashcard Vocab Learner" width="160">

# Word Flashcard Vocab Learner

在終端機把你自己的筆記變成英文字卡。程式按 CEFR 等級挑出文章中 B2 至 C2 的生字，加上解釋、例句和繁體中文翻譯，再用自適應的間隔重複排程器 FSRS 安排每一次溫習。以香港中學生為對象。

[English](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/README.md) · **繁體中文**

[![PyPI](https://img.shields.io/badge/PyPI-FF8FC4?style=for-the-badge)](https://pypi.org/project/word-flashcard-vocab-learner/)
[![Website](https://img.shields.io/badge/Website-7CC4FF?style=for-the-badge)](https://chaus9587-vocab-learner-demo-page.netlify.app/)
[![MIT License](https://img.shields.io/badge/MIT%20License-FFD166?style=for-the-badge)](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python%203.10%2B-7BE0B0?style=for-the-badge)](#下載)

[下載](#下載) · [使用方法](#使用方法) · [從原始碼建置](#從原始碼建置) · [示範 Notebook](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/tests/demo.ipynb)

</div>

## 功能

- **筆記進，生字表出。** 可以匯入文字、CSV、PDF、Word、Excel、HTML 檔，或者一頁書的相片。如果是文章，程式會保留 B2 至 C2 的生字和片語（以原形列出），由姊妹套件 [vocabulary-scanner](https://github.com/ShingWong08/vocabulary_scanner) 挑選，所以程式和掃描工具挑出的生字一樣。用掃描工具的範例文章，挑出的是 46 個生字；0.1 版挑了 72 個，連 `growth`、`new`、`markets` 也算在內。生字表則會保留表上每一個字。
- **按每個生字調整的溫習。** FSRS-6 會記下你記得每張字卡多久：容易的字幾星期後才再考，難的字幾日內就再考。用 1.9 億次真實溫習紀錄測試，它預測學生記得甚麼，比 0.1 版固定 1、2、4、7、14 日的盒準確得多（見[測試結果](#溫習怎樣排程)）。
- **五種溫習模式**：Meaning、Spelling、Listening、Speaking，以及由 AI 導師給回饋的 Sentence。
- **沒有 API key 也可以用。** 查字用免費的 [Free Dictionary API](https://freedictionaryapi.com/)。加上 LLM key 會多了中文翻譯和造句回饋；加上 ElevenLabs key 會多了讀音，以及 Listening 和 Speaking 模式。
- **所有東西放在同一個資料夾。** 字卡、備份、翻譯快取和讀音快取都在 `~/.word_flashcard`，不論你在哪個資料夾開啟程式。字卡是可以人手編輯的 JSON 檔，載入時錯誤的值會被修正。
- **匯出 CSV**，可以用 Excel、Google Sheets、Quizlet 或 Anki 開啟，中文不會變亂碼。
- **開放原始碼**，以 MIT 授權發佈。

## 下載

新版本發佈在 [PyPI](https://pypi.org/project/word-flashcard-vocab-learner/)。安裝後用 `word-flashcard` 開啟程式：

```powershell
pip install word-flashcard-vocab-learner
```

可選功能分成幾組，可以用逗號組合安裝，例如 `pip install "word-flashcard-vocab-learner[cefr,speech]"`。

| 指令 | 增加的功能 |
| --- | --- |
| `pip install word-flashcard-vocab-learner` | 查字、字卡、Meaning 和 Spelling 溫習、匯入 `.txt`／`.md`／`.csv`／`.tsv`、匯出 CSV |
| `pip install "word-flashcard-vocab-learner[cefr]"` | 匯入 PDF、Word（`.docx`）、Excel（`.xlsx`）和 HTML，並按 CEFR 等級挑選 B2 至 C2 的生字 |
| `pip install "word-flashcard-vocab-learner[ocr]"` | `[cefr]` 的全部功能，再加相片、掃描檔和掃描版 PDF 頁 |
| `pip install "word-flashcard-vocab-learner[speech]"` | 讀音，以及 Listening 和 Speaking 模式 |

> [!NOTE]
> 如果找不到 `word-flashcard` 指令（例如在 JupyterHub 用了 `pip install --user`），可以改為執行
> `python -m word_flashcard_vocab_learner`。

| 需求 | 原因 |
| --- | --- |
| Python 3.10 或以上 | 程式碼用了 `X \| None` 型別標註，要 3.10 才支援。 |
| 網絡 | 查字典，以及 LLM 和 ElevenLabs 功能。 |
| [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html)，`[ocr]` 用 | 讀取相片和掃描檔。Windows：[UB Mannheim 安裝程式](https://github.com/UB-Mannheim/tesseract/wiki)。macOS：`brew install tesseract`。Ubuntu 或 Debian：`sudo apt install tesseract-ocr`。JupyterHub 或其他沒有管理員權限的電腦：`conda install -c conda-forge tesseract`。 |
| PortAudio 和 [ffmpeg](https://ffmpeg.org/)，`[speech]` 用 | 用咪錄音，以及用 `ffplay` 播放讀音。 |

**由 0.1 版升級**

執行 `pip install -U word-flashcard-vocab-learner`。字卡第一次載入時會自動轉用 FSRS：每張字卡由它舊的盒的等候日數開始（盒 3 = 4 日），並保留原本的溫習日期。0.1 版會在你開啟程式的資料夾留下 `translation_cache/`、`audio_cache/` 和 `recording/`；0.2 版不再使用它們，可以刪除。如果想保留已儲存的翻譯，把 `translation_cache/zh-TW.json` 移到 `~/.word_flashcard/translation_cache/`。

## 使用方法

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

**查字及加入（Look up and add words）。** 輸入一個字看解釋和例句，再按 `y` 加入字卡。

**溫習今日到期的字卡（Review cards）**，每次 20 張。答錯的字卡會在這輪最後再出現一次。沒有到期的字卡時，可以練習全部字卡而不影響溫習日期。

| 模式 | 你要做甚麼 | 需要 |
| --- | --- | --- |
| Meaning | 看到生字，回想意思，然後自己評分 | 不用額外設定 |
| Spelling | 看解釋（生字被隱藏）、翻譯和提示，然後輸入生字 | 不用額外設定 |
| Listening | 聽生字讀音，然後輸入 | `[speech]` 和 `ELEVENLABS_API_KEY` |
| Speaking | 看提示，然後對着咪講出生字 | `[speech]` 和 `ELEVENLABS_API_KEY` |
| Sentence | 用生字造句，AI 導師會說句子對不對和原因 | `LLM_*` 設定 |

**從檔案匯入（Import words from a file）。** 輸入檔案路徑或者把檔案拖進視窗。程式會用分欄列出找到的生字，已在字卡中的不會列出；裝了 `[cefr]` 的話還會顯示每個生字的 CEFR 等級。按 Enter 加入全部，輸入 `1,3,5-8` 之類的編號加入部分，或者輸入 `n` 不加入。

| 檔案 | 讀取方法 | 需要 |
| --- | --- | --- |
| `.txt`、`.md` | 當作文字 | 不用額外設定 |
| `.csv`、`.tsv` | 第一欄是生字，如果有中文欄亦會讀取 | 不用額外設定 |
| `.pdf`、`.docx`、`.xlsx`、`.html` | 由 vocabulary-scanner 讀取每頁、段落和表格 | `[cefr]` |
| 掃描版 PDF 頁、`.png`、`.jpg`、`.tif`、`.bmp`、`.gif`、`.webp` | Tesseract OCR | `[ocr]` 和 Tesseract |

大部分行都很短的檔案，例如 `1. ambiguous - 含糊不清`，會當作生字表：程式取每行開頭的字，略過標題行。其他檔案當作文章：裝了 `[cefr]` 的話，程式會保留 B2 至 C2 的生字和片語，並以原形列出（`assumptions` 變成 `assumption`），和 `vocab-scanner` 挑出的完全一樣。第一次匯入時會下載一次 WordNet 資料，之後不規則的變化形式也能認出（`ran` 當作 `run`）。沒有 `[cefr]` 的話，程式會保留不在常用字表上的字，並略過人名。如果已設定 AI 導師，可以改為請它挑選最有用的生字。

**其他畫面。** *View my deck* 列出每張字卡的盒、下次溫習日期、分數和翻譯，每頁 30 張。*Progress* 顯示到期的字卡、準確率、每個盒有幾多張字卡，以及最常答錯的生字。*Export deck to CSV* 匯出可以用 Excel 開啟的檔案，中文不會變亂碼。*Edit a card* 修改串法、翻譯或意思。*Practise one word* 立即溫習一張字卡，不論它的溫習日期。

**刪除生字（Remove words）**：輸入要刪除甚麼。程式會先列出那些字卡，等你按 `y`；`u` 復原上一次刪除，而每次刪除前字卡都會複製到 `deck.backup.json`。

| 輸入 | 刪除 |
| --- | --- |
| `banana, accept` | 這些生字 |
| `1,3,5-8` | 列表中這些編號 |
| `amb*` | 以 `amb` 開頭的生字（`*` = 任何字母，`?` = 一個字母） |
| `box 1` | 盒 1 內的所有字卡（`box 5` 或 `mastered` = 已經熟記的生字） |
| `all` | 所有生字，要再輸入 `delete all` 確認 |

**設定。** 在你開啟程式的資料夾（或它上面任何一層資料夾）放一個 `.env` 檔，填上需要的設定。[`.env.example`](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/.env.example) 列出了全部設定。不要 commit `.env`。

| 變數 | 用途 |
| --- | --- |
| `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`、`LLM_TOP_P`、`LLM_MAX_TOKENS` | 中文翻譯、Sentence 模式和用 AI 挑選生字。任何相容 OpenAI 的 API 都可以用，例如 `https://integrate.api.nvidia.com/v1`。五項都設定好之前 AI 導師不會啟用，開始選單會列出缺少哪些。 |
| `LLM_SYSTEM_MESSAGE`、`LLM_TEMPERATURE`、`LLM_REASONING_EFFORT`、`LLM_TIMEOUT` | 只在你自己的程式碼呼叫 `connectGenAI` 或 `connectGenAIRequest` 時使用；AI 導師不需要它們。 |
| `ELEVENLABS_API_KEY` | 讀音、Listening 和 Speaking 模式。 |
| `WORD_FLASHCARD_DECK` | 字卡存放位置。預設：`~/.word_flashcard/deck.json`。 |
| `TESSERACT_CMD` | 如果 Tesseract 不在 `PATH` 上，亦不在 `C:\Program Files\Tesseract-OCR`，填 `tesseract.exe` 的完整路徑。 |

### 溫習怎樣排程

每張字卡都有一個**穩定度（stability）**：經過這麼多日之後，你十次仍然有九次記得它。答對會令它增加，容易的字和遲了溫習的字增加得更多；答錯會令它變回很小，並把那個字標記為較難。下次溫習在大約這麼多日之後（1 至 365 日）。這是用公開預設參數的 FSRS-6，寫在 [`fsrsScheduler.py`](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/src/word_flashcard_vocab_learner/fsrsScheduler.py)；它計算的穩定度和難度與 [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs) 函式庫的數字相同。看看兩個每次到期都答對的生字，其中一個第一次答錯：

| 生字 | FSRS 等候日數 | 固定的盒（0.1 版） |
| --- | --- | --- |
| 答對 4 次 | 2、11、46、163 日 | 2、4、7、14 日 |
| 答錯一次，再答對 3 次 | 1、2、6、17 日 | 1、2、4、7 日 |

為了檢查這樣是否真的較好，`benchmark/compareSchedulers.py` 會重播公開的 MaiMemo 資料集：193,406,048 次以中文為母語的學生溫習英文生字的紀錄。兩個排程器用同一條遺忘曲線，預測每個字到下次溫習時是否仍然記得。數字越低越好：

| 排程器 | Log loss | RMSE |
| --- | --- | --- |
| **FSRS-6，預設參數（0.2 版）** | **0.518** | **0.107** |
| 固定的盒，1/2/4/7/14 日（0.1 版） | 0.626 | 0.202 |
| 固定的盒，等候日數 ×0.25，按這份資料調校 | 0.567 | 0.171 |
| 每個字都猜同一個數字：76.3 % | 0.548 | 0.147 |

固定的盒比「每個字都猜 76 %」還要差，就算按這份資料調校過等候日數也一樣。FSRS 沒有按這份資料調校，誤差（RMSE）仍然差不多只有盒的一半。對這批學生來說它仍然略為樂觀（平均預測 83 % 記得，實際是 76 %）。預測越準，每次溫習就越能安排在快要忘記之前，而不是太早（白做一次）或太遲。

進度畫面會按穩定度把字卡分成 5 個盒：少於 2 日、2–3 日、4–6 日、7–13 日，以及 14 日或以上（盒 5，已熟記）。

**程式建立的檔案**

| 路徑 | 內容 |
| --- | --- |
| `~/.word_flashcard/deck.json` | 你的字卡和溫習狀態 |
| `~/.word_flashcard/deck.backup.json` | 上一次刪除前的字卡 |
| `~/.word_flashcard/translation_cache/zh-TW.json` | 已儲存的翻譯，每個生字只翻譯一次 |
| `~/.word_flashcard/audio_cache/words/` | 已儲存的讀音，每個生字只產生一次 |
| 系統的暫存資料夾 | 咪錄音，轉成文字後會刪除 |

如果程式執行期間完全讀不到字卡檔案，會先把它複製成 `deck.json.damaged`，再用記憶中的字卡覆寫。如果寫入不了，程式會通知你，然後繼續。

## 從原始碼建置

需要 Python 3.10 或以上和 Git。

```powershell
git clone https://github.com/ShingWong08/word-flashcard-vocab-learner.git
cd word-flashcard-vocab-learner
python -m venv env
.\env\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

macOS 和 Linux 用 `source env/bin/activate` 啟用。`[dev]` 會安裝 pytest 和 vocabulary-scanner，所以 CEFR 匯入亦會被測試。測試不會呼叫真正的 API，不會下載 WordNet，亦不會動到你的字卡。

| 工作 | 結果 |
| --- | --- |
| `pytest` | 執行 `tests/` 內所有測試 |
| `pip install black`，然後 `black src tests benchmark` | 排版程式碼（每行 88 字元，Python 3.10 語法） |
| `python benchmark/compareSchedulers.py` | 上面的排程器比較。第一次會把資料（593 KB）下載到 `benchmark/data/` |
| `jupyter lab tests/demo.ipynb` | 示範 Notebook，一步一步展示套件的每個部分（需要 `pip install jupyterlab`） |
| `pip install flit`，然後 `flit build` | `dist/` 內的 wheel 和原始碼壓縮檔 |

套件在 `src/word_flashcard_vocab_learner/`：

| 模組 | 用途 |
| --- | --- |
| `__init__.py` | 命令列程式和主選單 |
| `flashCard.py`、`cardDeck.py` | `Card` 資料類別；載入、儲存、備份和尋找字卡 |
| `fsrsScheduler.py` | FSRS-6：穩定度、難度、溫習日期和盒 |
| `reviewCards.py` | 溫習和檢查答案 |
| `importVocabulary.py` | 讀取檔案並從中找出生字 |
| `exportDeckToCSV.py`、`removeWords.py`、`showProgress.py` | 匯出、刪除和進度畫面 |
| `genAITutor.py`、`connectGenAI.py`、`connectGenAIRequest.py` | 用 LLM 翻譯、造句回饋和挑選生字 |
| `speechHelper.py`、`textToSpeech.py`、`speechToText.py` | 用 ElevenLabs 讀音和聆聽口頭答案 |
| `connectFreeDictionaryAPI.py` | 查字典 |
| `terminalDisplay.py`、`userInput.py`、`chatColor.py` | 畫面排版、提示輸入和顏色 |

## 支援

錯誤報告和功能建議請到 [GitHub Issues](https://github.com/ShingWong08/word-flashcard-vocab-learner/issues)。請寫明你的版本（`pip show word-flashcard-vocab-learner`），並貼上程式顯示的內容。

<a href="https://star-history.com/#ShingWong08/word-flashcard-vocab-learner&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=ShingWong08/word-flashcard-vocab-learner&type=Date&theme=dark">
    <img alt="Star history" src="https://api.star-history.com/svg?repos=ShingWong08/word-flashcard-vocab-learner&type=Date" width="640">
  </picture>
</a>

## 授權

Word Flashcard Vocab Learner 以 [MIT 授權](https://github.com/ShingWong08/word-flashcard-vocab-learner/blob/main/LICENSE)發佈。CEFR 詞表隨 vocabulary-scanner 提供，各有自己的授權。測試排程器時下載的 MaiMemo 資料集（Ye、Su 和 Cao，KDD 2022，[doi:10.7910/DVN/VAGUL0](https://doi.org/10.7910/DVN/VAGUL0)，CC BY-NC 4.0）不包括在套件內。
