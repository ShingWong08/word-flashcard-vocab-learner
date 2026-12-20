"""
Run the app with python -m word_flashcard_vocab_learner, for when the word-flashcard
command is not on PATH (e.g. after pip install --user on JupyterHub).
"""

from word_flashcard_vocab_learner import main

if __name__ == "__main__":
    main()
