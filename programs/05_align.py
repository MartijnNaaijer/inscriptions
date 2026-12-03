"""Phase 5, step 2: align Aḥituv's diplomatic transcriptions with the letters of 0.2.

For every inscription with a file in source/lines/ (format: source/lines/README.md), the
letters of the dataset (the signs of type cons, from extrabiblical 0.2) are aligned with the
letters of Aḥituv's transcription. The letters themselves are never changed. From the
alignment each sign gets
    line   the line it stands on in Aḥituv
    unc    1 if Aḥituv marks the letter as damaged or uncertain (dot above)
    rec    1 if the letter is lost and restored: Aḥituv has it in brackets, or 0.2 has a letter
           where Aḥituv has a gap
    cor    1 if the scribe omitted it and it is restored (Aḥituv « »)
    sup    1 if it is not written on the object at all: 0.2 spells out a numeral or a measure
           sign (Aḥituv $), or completes an abbreviation (Aḥituv ( ))
and each word divider in Aḥituv (a dot, or the stroke | that Mesha uses between sections) is
placed after the word of 0.2 that it follows.

Everything that does not fit is reported in intermediate/ahituv_mismatches.tsv and decided
by hand:
    letter      Aḥituv reads another letter than 0.2 (ש and שׂ/שׁ count as the same)
    only_0.2    0.2 has a letter that Aḥituv does not have (outside a gap)
    only_ahituv Aḥituv has a letter that 0.2 does not have (not counting { } letters)
    divider     a word divider in Aḥituv falls inside a word of 0.2, after a proclitic (a word
                without a trailer, such as W or the article), or after text that 0.2 does not
                have (a second divider after the same word); not placed

Writes intermediate/sign_lines_p5.tsv, intermediate/dividers_p5.tsv and
intermediate/ahituv_mismatches.tsv.

Usage:
    python programs/05_align.py
"""

import collections
import csv
import os
import sys

import lines
from common import INTER, ROOT, read_tsv, stage_path
from lines import file_name

LINES = os.path.join(ROOT, 'source', 'lines')
GAP_COST = 0.01        # absorbing a 0.2 letter into a gap: almost free, but a match is better
MISMATCH_COST = 1.0
INDEL_COST = 1.0
BOUNDARY_COST = 0.001  # tie-break: letters before a divider in Aḥituv and word ends in 0.2 match


def same(a, b):
    return a == b or {a, b} <= {'C', 'F'}


def parse(path):
    """The tokens that take part in the alignment: letters, gaps, numerals and dividers."""
    return [t for t in lines.parse(path) if t[0] in ('L', 'G', 'N', 'D')]


def align(src, ahi, src_end, ahi_div):
    """src: list of letters; ahi: list of L/G/N tokens; src_end[i]: src[i] ends a word of 0.2;
    ahi_div[j]: a divider follows ahi[j] in Aḥituv. Returns the steps (kind, i, j) of the
    cheapest alignment."""
    n, m = len(src), len(ahi)
    INF = float('inf')
    cost = [[INF] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    cost[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            c = cost[i][j]
            if c == INF:
                continue
            tok = ahi[j] if j < m else None
            if tok and tok[0] in ('G', 'N'):
                if i < n and c + GAP_COST < cost[i + 1][j]:          # gap absorbs src[i]
                    cost[i + 1][j] = c + GAP_COST; back[i + 1][j] = ('absorb', i, j)
                if c < cost[i][j + 1]:                                # gap ends
                    cost[i][j + 1] = c; back[i][j + 1] = ('endgap', i, j)
            if tok and tok[0] == 'L':
                if i < n:
                    d = 0 if same(src[i], tok[1]) else MISMATCH_COST
                    if ahi_div[j] != src_end[i]:
                        d += BOUNDARY_COST
                    if c + d < cost[i + 1][j + 1]:
                        cost[i + 1][j + 1] = c + d; back[i + 1][j + 1] = ('match', i, j)
                ins = 0 if tok[4] in ('rem', 'cor', 'sup') else INDEL_COST
                if c + ins < cost[i][j + 1]:
                    cost[i][j + 1] = c + ins; back[i][j + 1] = ('only_ahituv', i, j)
            if i < n and c + INDEL_COST < cost[i + 1][j]:
                cost[i + 1][j] = c + INDEL_COST; back[i + 1][j] = ('only_src', i, j)
    steps = []
    i, j = n, m
    while (i, j) != (0, 0):
        step = back[i][j]
        steps.append(step)
        kind, pi, pj = step
        i, j = {'absorb': (pi, pj), 'endgap': (pi, pj), 'match': (pi, pj),
                'only_ahituv': (pi, pj), 'only_src': (pi, pj)}[kind]
    return list(reversed(steps))


def main():
    words = {w['word']: w for w in read_tsv(stage_path('words'))}
    signs = read_tsv(stage_path('signs'))
    inscriptions = read_tsv(os.path.join(INTER, 'inscriptions.tsv'))
    signs_of_word = collections.defaultdict(list)
    for s in signs:
        signs_of_word[s['word']].append(s)

    sign_rows, divider_rows, mismatch_rows = [], [], []
    done, missing = [], []
    for ins in inscriptions:
        if not ins['src_book']:
            continue            # a text that is not in etcbc/extrabiblical (Phase 6)
        path = os.path.join(LINES, file_name(ins['inscription']))
        if not os.path.exists(path):
            missing.append(ins['inscription'])
            continue
        done.append(ins['inscription'])
        ws = [str(w) for w in range(int(ins['first_word']), int(ins['last_word']) + 1)
              if str(w) in words]
        ins_signs = [s for w in ws for s in signs_of_word[w]]
        cons = [s for s in ins_signs if s['type'] == 'cons']
        src = [s['sign'] for s in cons]
        tokens = parse(path)
        ahi = [t for t in tokens if t[0] in ('L', 'G', 'N')]
        # position of each L/G/N token among all tokens, to find the dividers after it
        tok_index = [k for k, t in enumerate(tokens) if t[0] in ('L', 'G', 'N')]
        # ends of graphical words: the last letter of a word with a trailer (not a proclitic)
        src_end = [(k + 1 == len(cons) or cons[k + 1]['word'] != cons[k]['word'])
                   and (words[cons[k]['word']]['g_suffix'] != '' or k + 1 == len(cons))
                   for k in range(len(cons))]
        ahi_div = [k + 1 < len(tokens) and tokens[k + 1][0] == 'D' for k in tok_index]
        steps = align(src, ahi, src_end, ahi_div)

        info = {}                   # src index -> (line, unc, rec, cor, sup)
        ahi_to_src = {}             # ahi index -> last src index aligned to it
        last_line = ahi[0][2] if ahi[0][0] == 'L' else ahi[0][1]

        def context(i):
            return ''.join(src[max(0, i - 6):i]) + '|' + src[i] + '|' + ''.join(src[i + 1:i + 7]) \
                if i is not None and i < len(src) else ''

        for kind, i, j in steps:
            tok = ahi[j] if j < len(ahi) else None
            if kind == 'absorb':
                line = tok[1]
                info[i] = (line, 0, int(tok[0] == 'G'), 0, int(tok[0] == 'N'))
                ahi_to_src[j] = i
                last_line = line
            elif kind == 'match':
                line = tok[2]
                info[i] = (line, int(tok[3]), int(tok[4] == 'rec'), int(tok[4] == 'cor'),
                           int(tok[4] == 'sup'))
                ahi_to_src[j] = i
                last_line = line
                if not same(src[i], tok[1]):
                    mismatch_rows.append((ins['inscription'], line, 'letter',
                                          f'0.2 {src[i]}, Aḥituv {tok[1]}', context(i)))
            elif kind == 'only_src':
                info[i] = (last_line, 0, 0, 0, 0)
                mismatch_rows.append((ins['inscription'], last_line, 'only_0.2', src[i],
                                      context(i)))
            elif kind == 'only_ahituv':
                last_line = tok[2]
                if tok[4] not in ('rem', 'cor', 'sup'):
                    mismatch_rows.append((ins['inscription'], tok[2], 'only_ahituv', tok[1],
                                          context(i)))
            # endgap: nothing

        # signs: lines and flags; empty signs take the line of the sign before them
        cons_pos = {s['sign_node']: k for k, s in enumerate(cons)}
        prev_line = info[0][0] if info else ''
        for s in ins_signs:
            if s['sign_node'] in cons_pos:
                line, unc, rec, cor, sup = info[cons_pos[s['sign_node']]]
                prev_line = line
            else:
                line, unc, rec, cor, sup = prev_line, 0, 0, 0, 0
            sign_rows.append((s['sign_node'], ins['inscription'], line, unc, rec, cor, sup))

        # dividers: after the src letter aligned with the last L/G/N token before the divider
        src_word = [s['word'] for s in cons]
        placed = set()
        for k, t in enumerate(tokens):
            if t[0] != 'D':
                continue
            prev = [a for a, ti in enumerate(tok_index) if ti < k]
            src_i = None
            for a in reversed(prev):
                if a in ahi_to_src:
                    src_i = ahi_to_src[a]
                    break
            if src_i is None:
                mismatch_rows.append((ins['inscription'], t[1], 'divider', 'no letter before it', ''))
                continue
            w = src_word[src_i]
            last_of_word = src_i + 1 == len(src) or src_word[src_i + 1] != w
            if last_of_word and words[w]['g_suffix'] == '' and src_i + 1 < len(src):
                mismatch_rows.append((ins['inscription'], t[1], 'divider',
                                      f'after the proclitic {words[w]["g_word"]}', context(src_i)))
            elif last_of_word and w in placed:
                # the text between the two dividers is not in 0.2 (a letter only Aḥituv has, or
                # a gap that 0.2 leaves empty)
                mismatch_rows.append((ins['inscription'], t[1], 'divider',
                                      f'second divider after {words[w]["g_word"]}', context(src_i)))
            elif last_of_word:
                placed.add(w)
                divider_rows.append((w, ins['inscription'], t[1], t[2]))
            else:
                mismatch_rows.append((ins['inscription'], t[1], 'divider',
                                      f'inside word {words[w]["g_word"]}', context(src_i)))

    with open(os.path.join(INTER, 'sign_lines_p5.tsv'), 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(['sign_node', 'inscription', 'line', 'unc', 'rec', 'cor', 'sup'])
        out.writerows(sign_rows)
    with open(os.path.join(INTER, 'dividers_p5.tsv'), 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(['after_word', 'inscription', 'line', 'mark'])
        out.writerows(divider_rows)
    with open(os.path.join(INTER, 'ahituv_mismatches.tsv'), 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(['inscription', 'line', 'kind', 'what', 'context_0.2'])
        out.writerows(mismatch_rows)

    print(f'aligned: {", ".join(done)}')
    if missing:
        print(f'no line file yet: {", ".join(missing)}')
    c = collections.Counter((r[0], r[2]) for r in mismatch_rows)
    flags = collections.Counter()
    for r in sign_rows:
        flags['unc'] += r[3]; flags['rec'] += r[4]; flags['cor'] += r[5]; flags['sup'] += r[6]
    print(f'signs: {len(sign_rows)}, flags: {dict(flags)}, dividers: {len(divider_rows)}')
    for ins in done:
        found = {k[1]: v for k, v in c.items() if k[0] == ins}
        print(f'  {ins}: {found if found else "no mismatches"}')


if __name__ == '__main__':
    main()
