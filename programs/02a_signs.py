"""Phase 2a: one sign per letter, as the slots of the dataset.

Reads the words of a stage (default: p3, words_p3.tsv; --stage p1 for words.tsv) and
writes the signs of that stage (signs_p3.tsv or signs.tsv), one row per sign, in text order:

    sign        sign number (1, 2, ...): the future slot
    word        the word (row number in words.tsv) the sign belongs to
    sign        the letter in ETCBC transcription (>, B, G, ... <, C, F)
    sign_utf8   the letter in Hebrew script, as in g_cons_utf8 (final forms, shin/sin dots)
    type        cons   a consonant
                empty  no letter: the word has an empty g_cons

Every word gets at least one sign. Words with an empty g_cons are the elided article (20,
as in the BHSA) and, before Phase 3, the six '*' words (a 1sg suffix without a letter, merged
into its host in Phase 3); each gets one empty sign. Word dividers, numerals and the flags (unc, rec, cor, rem) are added
in Phase 5, from Aḥituv.

Usage:
    python programs/02a_signs.py [--stage p1|p3]
"""

import csv
import os
import sys
import unicodedata

from common import stage_arg, stage_path

LETTERS = set('><BCDFGHJKLMNPQRSTVWXYZ')


def graphemes(text):
    """Split Hebrew text into letters, keeping combining marks (shin/sin dot) with their letter."""
    out = []
    for ch in text:
        if out and unicodedata.combining(ch):
            out[-1] += ch
        else:
            out.append(ch)
    return out


def main():
    stage, args = stage_arg(sys.argv[1:])
    if '--stage' not in sys.argv:
        stage = 'p3'
    if stage not in ('p1', 'p3'):
        # p4 and p5 use the signs of p3; p6 adds the signs of programs/06_new_texts.py
        sys.exit(f'signs are made for stage p1 or p3, not {stage}')
    WORDS, SIGNS = stage_path('words', stage), stage_path('signs', stage)
    with open(WORDS, encoding='utf-8', newline='') as fh:
        words = list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))

    problems = []
    signs = []
    for w in words:
        cons, utf8 = w['g_cons'], w['g_cons_utf8']
        if cons == '':
            if utf8 != '':
                problems.append(f'word {w["word"]}: empty g_cons but g_cons_utf8 {utf8!r}')
            signs.append((w['word'], '', '', 'empty'))
            continue
        letters = graphemes(utf8)
        if len(letters) != len(cons):
            problems.append(f'word {w["word"]}: {cons!r} and {utf8!r} differ in length')
            continue
        for c, u in zip(cons, letters):
            if c not in LETTERS:
                problems.append(f'word {w["word"]}: unexpected character {c!r} in {cons!r}')
            signs.append((w['word'], c, u, 'cons'))

    if problems:
        print('PROBLEMS:')
        for p in problems:
            print('  ' + p)
        sys.exit(1)

    with open(SIGNS, 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(['sign_node', 'word', 'sign', 'sign_utf8', 'type'])
        for i, s in enumerate(signs, 1):
            out.writerow((i,) + s)

    # checks
    by_word = {}
    for word, c, _, _ in signs:
        by_word[word] = by_word.get(word, '') + c
    assert len(by_word) == len(words), 'a word without signs'
    assert all(by_word[w['word']] == w['g_cons'] for w in words), 'signs do not spell g_cons'
    n_empty = sum(1 for s in signs if s[3] == 'empty')
    print(f'stage {stage}: words: {len(words)}, signs: {len(signs)} ({len(signs) - n_empty} letters, '
          f'{n_empty} empty)')
    print('all checks passed')


if __name__ == '__main__':
    main()
