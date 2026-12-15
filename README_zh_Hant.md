# Word flashcard vocabulary learner

[English](README.md) · **繁體中文**

在終端機學英文生字的程式。查一個字，存成字卡，程式會在 1、2、4、7 和 14 日後再考你（Leitner 系統），直到你記熟為止。中文翻譯用繁體中文，以香港中學生為對象。

解釋和例句來自 [Free Dictionary API](https://freedictionaryapi.com/)，不用 key。完全沒有 API key 也可以查字、匯入、用 Meaning 和 Spelling 模式溫習，以及匯出。加上 LLM key 會多了中文翻譯和造句回饋；加上 ElevenLabs key 會多了讀音，以及 Listening 和 Speaking 模式。

| 溫習模式 | 你要做甚麼 | 需要 |
| --- | --- | --- |
| Meaning | 看到生字，回想意思，然後自己評分 | 不用額外設定 |
| Spelling | 看解釋（生字被隱藏）、翻譯和提示，然後輸入生字 | 不用額外設定 |
| Listening | 聽生字讀音，然後輸入 | 語音 |
| Speaking | 看提示，然後對着咪講出生字 | 語音 |
| Sentence | 用生字造句，由 AI 導師給回饋 | `LLM_*` 設定 |

## 系統需求

- Python 3.10 或以上。
- 語音功能：PortAudio 函式庫（錄音用）和 `PATH` 上的 [ffmpeg](https://ffmpeg.org/)（播放用）。
- 匯入掃描檔和相片：[Tesseract OCR](https://github.com/tesseract-ocr/tesseract)。Windows 用 [UB Mannheim 安裝程式](https://github.com/UB-Mannheim/tesseract/wiki) 最方便。

## 安裝

```bash
python -m venv env
env\Scripts\activate          # Windows
# source env/bin/activate     # macOS / Linux

pip install .                 # 核心功能
pip install ".[speech]"       # + 語音轉文字／文字轉語音
pip install ".[documents]"    # + 從 PDF 和 Word (.docx) 匯入
pip install ".[ocr]"          # + 從掃描檔和相片匯入（亦需要 Tesseract OCR）
pip install ".[dev]"          # + pytest
```

可以組合安裝：`pip install ".[speech,documents]"`。

另外有一個 `requirements.txt`，套件相同但沒有寫版本，所以 `pip install -r requirements.txt` 會裝每個套件的最新版。可選的套件已被註解，把需要的那些前面的 `#` 刪掉即可。它只會安裝套件，`word-flashcard` 指令要用 `pip install .` 才有。

## API key 和設定

把 `.env.example` 複製成 `.env`，填上需要的項目。`.env` 已被 git 忽略，不要 commit。

| 變數 | 用途 |
| --- | --- |
| `LLM_API_KEY` 及下面其他 `LLM_*` 設定 | 中文翻譯、造句回饋，以及從文章挑選生字（`genAITutor`，經 `connectGenAI`） |
| `ELEVENLABS_API_KEY` | 讀音、Listening 和 Speaking 模式（`textToSpeech`、`speechToText`） |
| `WORD_FLASHCARD_DECK` | 可選。字卡存放位置，預設：`~/.word_flashcard/deck.json`。開頭的 `~` 會被展開 |
| `TESSERACT_CMD` | 可選。如果 Tesseract OCR 不在 `PATH` 上，填 `tesseract.exe` 的完整路徑 |

LLM 設定在程式碼中沒有預設值：每一項都必須在 `.env` 設定（或者以參數傳入，參數永遠優先於 `.env`）。缺少任何一項會出現 `RuntimeError: LLM_... is not configured`。任何相容 OpenAI 的 API 都可以用；`.env.example` 附有 NVIDIA（`https://build.nvidia.com`，key 以 `nvapi-` 開頭）可用的設定。

| 變數 | 例子 | 用途 |
| --- | --- | --- |
| `LLM_BASE_URL` | `https://integrate.api.nvidia.com/v1` | 兩個 client（完整的 `.../chat/completions` 網址亦可） |
| `LLM_MODEL` | `minimaxai/minimax-m3.1-flash` | 兩個 client |
| `LLM_SYSTEM_MESSAGE` | `You are an AI assistant.` | 兩個 client |
| `LLM_TEMPERATURE` | `1.0` | 兩個 client |
| `LLM_TOP_P` | `1.0` | 兩個 client |
| `LLM_MAX_TOKENS` | `2000` | 兩個 client |
| `LLM_REASONING_EFFORT` | `low` | `connectGenAIRequest` |
| `LLM_TIMEOUT` | `60`（秒） | `connectGenAIRequest` |

AI 導師（`genAITutor`）會傳入自己的 system message 和 temperature，所以它需要 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`、`LLM_TOP_P` 和 `LLM_MAX_TOKENS`。五項都設定好之前，Sentence 模式和翻譯不會啟用，開始選單會列出缺少哪些。

供應商會停用舊模型：如果呼叫出現 `410 Gone`，從 `https://integrate.api.nvidia.com/v1/models`（或你的供應商的列表）選一個現有模型，更新 `LLM_MODEL`。NVIDIA 回傳 `401 Unauthorized` 代表 key 不是 NVIDIA 的 key（例如佔位用的 `YOUR_LLM_API_KEY`）；`nvapi-` key 錯誤則會是 `403`。

## 使用方法

```bash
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

1. **Look up and add words（查字及加入）。** 輸入一個字看解釋，再按 `y` 加入字卡。
2. **Review cards（溫習）。** 選一個模式，溫習今日到期的字卡，每次 20 張。答錯的字卡會在這輪最後再出現一次。到期的超過 20 張，看完總結後可以立即開始下一批 20 張。沒有到期的字卡時，可以練習全部字卡而不影響進度。
3. **Import words from a file（從檔案匯入）。** 見[匯入生字](#匯入生字)。
4. **View my deck（查看字卡）。** 列出每個生字的編號、盒（1 至 5）、下次溫習日期、分數和翻譯。字卡多的話每頁 30 個（Enter 看下一頁，`q` 返回）。終端機較窄時，每張字卡顯示成一行而不是表格；過長的生字或翻譯會用 `…` 截短，讓各欄保持對齊。
5. **Progress（進度）。** 今日和本星期到期的生字、準確率、每個盒有幾多張字卡，以及最常答錯的生字。
6. **Export deck to CSV（匯出 CSV）。** 檔案可以用 Excel 打開而中文不會變亂碼，亦可以匯入 Quizlet、Anki、Google Sheets，或者匯回這個程式。
7. **Remove words（刪除生字）。** 見[刪除生字](#刪除生字)。
8. **Edit a card（編輯字卡）。** 輸入生字，不想改的問題直接按 Enter。可以修改串法（除非新串法已在字卡中）、中文翻譯和意思（一行）。輸入 `-` 清除翻譯或意思。
9. **Practise one word（練習單一生字）。** 輸入生字，選一個模式，立即溫習那張字卡，不論它的溫習日期。它的盒和下次溫習日期會像平常溫習一樣改變。

輸入 `c`、`clear` 或 `cls` 清除畫面。

每張字卡答完都會儲存。如果字卡檔案寫入不了（例如資料夾是唯讀），程式會通知你一次然後繼續，你不會失去這輪餘下的部分。這輪結束時會提醒你進度沒有儲存。

### 刪除生字

畫面會用分欄列出你的生字，編號和 **View my deck** 相同。然後輸入要刪除甚麼：

| 輸入 | 刪除 |
| --- | --- |
| `banana, accept` | 這些生字（用逗號分隔） |
| `1,3,5-8` | 列表中這些編號 |
| `amb*` | 以 `amb` 開頭的生字（`*` = 任何字母，`?` = 一個字母） |
| `box 1` | 盒 1 內的所有字卡（`box 5` 或 `mastered` = 已經熟記的生字） |
| `all` | 字卡中所有生字 |

可以混合使用，例如 `banana, 3, 5-8`。程式會先顯示將要刪除甚麼，等你按 `y`。刪除全部要輸入 `delete all`。只要輸入的任何部分有錯字，就甚麼都不會刪除。

- `u` 復原上一次刪除，字卡連同盒、溫習日期和分數一併放回。可以復原多次。
- `l` 再次顯示列表，`h` 顯示說明。每次刪除後會顯示新的編號。
- 每次刪除之前，字卡會複製到字卡檔案旁邊的 `deck.backup.json`。

### 匯入生字

輸入檔案路徑或者把檔案拖進視窗。程式會讀取檔案、找出生字並列出編號，已在字卡中的生字不會列出。按 Enter 加入全部，輸入 `1,3,5-8` 之類的編號加入部分，或者輸入 `n` 不加入。每個生字加入前都會查字典，如果已設定 AI 導師還會翻譯。

| 檔案 | 讀取方法 | 需要 |
| --- | --- | --- |
| `.txt`、`.md` | 當作文字 | 不用額外設定 |
| `.csv`、`.tsv` | 第一欄是生字，如果有中文欄亦會讀取 | 不用額外設定 |
| `.pdf` | 每頁的文字；掃描頁會經 OCR | `.[documents]`，掃描檔另需 OCR |
| `.docx` | 段落和表格 | `.[documents]` |
| `.png`、`.jpg`、`.jpeg`、`.bmp`、`.gif`、`.tif`、`.tiff`、`.webp` | OCR | `.[ocr]` 和 Tesseract |

不支援舊式 Word `.doc` 檔，請先另存為 `.docx`。

程式會判斷檔案是生字表還是文章，兩者處理方法不同。

生字表是大部分行都很短的檔案，例如 `1. ambiguous - 含糊不清` 或 `reluctant: not willing`。程式取每行開頭的字。`Unit 3 vocabulary` 這類標題行會略過，讀起來像句子的行（以 `.`、`!` 或 `?` 結尾）、連結和電郵地址亦會略過。

文章是指一篇文章、一個故事或一頁筆記。程式會取較少見的字，略過人名、少於 3 個字母的字，以及非常常見的字和它們的變化形式（`showed`、`making`）。開始前會先移除 Markdown front matter（`--- … ---`）、連結和電郵地址，所以它們不會被當成生字。如果已設定 AI 導師（`LLM_*` 設定），可以改為請它挑選最有用的生字。

這個程式匯出的 CSV 有 `Chinese` 一欄，所以再匯入時翻譯會連同字典解釋一併回來。只會加入字卡中沒有的生字，所以同一個檔案匯入兩次不會有任何改變。

### 間隔重複的運作方式

每張字卡都在五個盒其中一個。答對升一個盒，答錯回到盒 1。

| 盒 | 下次溫習 |
| --- | --- |
| 1 | 1 日後 |
| 2 | 2 日後 |
| 3 | 4 日後 |
| 4 | 7 日後 |
| 5 | 14 日後 |

### 程式建立的檔案

| 路徑 | 內容 |
| --- | --- |
| `~/.word_flashcard/deck.json` | 你的字卡和進度 |
| `~/.word_flashcard/deck.backup.json` | 上一次刪除前的字卡 |
| `translation_cache/zh-TW.json` | 已儲存的翻譯，每個生字只翻譯一次 |
| `audio_cache/words/` | 已儲存的讀音，每個生字只產生一次 |
| `recording/` | 咪錄音，轉成文字後會刪除 |

快取和錄音資料夾會建立在你執行 `word-flashcard` 的資料夾內。

你可以人手編輯 `deck.json`。缺少或錯誤的值，例如意思是 null、盒不在 1 至 5、計數器存成文字，都會在載入時修正，所以一個壞掉的項目不會令程式停止。如果程式執行期間完全讀不到檔案，會先把它複製成 `deck.json.damaged`，再用記憶中的字卡覆寫。

## 專案結構

套件在 `src/word_flashcard_vocab_learner/`。

| 模組 | 用途 |
| --- | --- |
| `__init__.py` | 命令列程式和主選單 |
| `flashCard.py` | `Card` 資料類別 |
| `cardDeck.py` | 載入、儲存、備份、加入、刪除和尋找字卡 |
| `leitnerScheduler.py` | Leitner 盒和溫習日期 |
| `reviewCards.py` | 溫習（`reviewCards()`）和檢查答案 |
| `importVocabulary.py` | 讀取文字、CSV、PDF、Word 和圖片（OCR），並從中找出生字（`importVocabulary()`） |
| `exportDeckToCSV.py` | 把字卡匯出成 CSV（`exportDeckToCSV()`）；看似試算表公式的文字會被處理成無害 |
| `removeWords.py` | 刪除生字畫面（`removeWords()`：按生字、編號、模式、盒或全部刪除，可復原） |
| `showProgress.py` | 進度畫面（`showProgress()`） |
| `genAITutor.py` | 中文翻譯、造句回饋和從文章挑選生字（使用 `connectGenAI`） |
| `speechHelper.py` | 讀音（附快取）和聆聽口頭答案（使用 `textToSpeech`、`speechToText`） |
| `terminalDisplay.py` | 換行、段落標題和分欄 |
| `connectFreeDictionaryAPI.py` | 查字典 |
| `connectGenAI.py`、`connectGenAIRequest.py` | LLM API 連線 |
| `textToSpeech.py`、`speechToText.py` | ElevenLabs 語音 API |
| `userInput.py`、`chatColor.py` | 提示輸入和彩色終端機輸出 |

## 執行測試

```bash
pip install ".[dev]"
pytest
```

測試不會呼叫真正的 API，亦不會動到你真正的字卡。
