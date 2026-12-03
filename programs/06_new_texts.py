"""Phase 6: the texts that are not in etcbc/extrabiblical.

The rows of docs/inscriptions.tsv without src_book are texts that Aḥituv has and 0.2 does not.
Their letters, lines, dividers and sign flags come from the line file (source/lines/), their
words and morphology from docs/new_words.tsv (reviewed by hand, drafted by
06a_draft_morphology.py). They have no syntax (annotation: morphology).

docs/new_words.tsv: one row per word, in text order, with the columns
    inscription, line, g_cons, lex, sp, vs, vt, ps, nu, gn, st, prs, gloss, note
An empty vs, vt, ps, nu, gn or st is NA; an empty prs is absent or n/a, as in the BHSA (absent
for adjv, inrg, intj, prep, subs and verb); an empty gloss is taken from the dataset or the
BHSA (a lexeme found in neither must have one). A word without letters (the elided article)
has an empty g_cons. A word with sp unknown and an empty lex is a fragment.

The words must spell the letters of the line file, in order: the concatenation of their g_cons
is the letter stream; a word does not cross a divider, a space, a gap or a numeral, only the
end of a line marked with -. The trailer (g_suffix) of a word is empty if the next word follows
without any of those (a proclitic such as W, B, L, M or H), else a space.

Derived: pdp (the most frequent pdp of the lexeme in the BHSA, else sp), ls (BHSA, else none),
lex_utf8, g_word (= g_cons), the Hebrew script, prs_ps/nu/gn and suffix_person/number/gender
from the prs code, and g_prs (+ the consonants of the suffix). The morpheme features (g_lex,
g_pfm, g_vbs, g_vbe, g_nme, g_uvf and their values) are left empty, and so is number.

Numerals ($ in the line file) become signs of type num after the word before them, like the
word dividers (type sep); they belong to the line, not to a word.

New words are numbered from 20001, new signs from 100001. Writes
    intermediate/words_new.tsv, signs_new.tsv, sign_lines_new.tsv, extras_new.tsv
and the files of stage p6, which add them to those of p5:
    intermediate/words_p6.tsv, signs_p6.tsv, sign_lines_p6.tsv, extras_p6.tsv
extras: the signs after a word that belong to no word (dividers and numerals): after_word,
inscription, line, mark, type, unc.

Usage:
    python programs/06_new_texts.py [bhsa tf folder]
"""

import collections
import csv
import os
import re
import sys

from tf.fabric import Fabric

import lines
from common import INTER, ROOT, read_tsv, stage_path

BHSA = os.path.join(os.path.expanduser('~'), 'text-fabric-data', 'github', 'ETCBC', 'bhsa',
                    'tf', '2021')
FIRST_WORD = 20001
FIRST_SIGN = 100001
NA_FEATURES = ['vs', 'vt', 'ps', 'nu', 'gn', 'st']
PRS_ABSENT = {'adjv', 'inrg', 'intj', 'prep', 'subs', 'verb'}
PRS = {   # BHSA prs code -> person, number, gender
    'J': ('p1', 'sg', 'unknown'), 'NJ': ('p1', 'sg', 'unknown'), 'NW': ('p1', 'pl', 'unknown'),
    'K': ('p2', 'sg', 'm'), 'K=': ('p2', 'sg', 'f'), 'KM': ('p2', 'pl', 'm'),
    'H': ('p3', 'sg', 'f'), 'H=': ('p3', 'sg', 'm'), 'W': ('p3', 'sg', 'm'),
    'HW': ('p3', 'sg', 'm'), 'M': ('p3', 'pl', 'm'), 'HM': ('p3', 'pl', 'm'),
}
HEBREW = {
    '>': 'א', 'B': 'ב', 'G': 'ג', 'D': 'ד', 'H': 'ה', 'W': 'ו', 'Z': 'ז', 'X': 'ח',
    'V': 'ט', 'J': 'י', 'K': 'כ', 'L': 'ל', 'M': 'מ', 'N': 'נ', 'S': 'ס', '<': 'ע',
    'P': 'פ', 'Y': 'צ', 'Q': 'ק', 'R': 'ר', 'F': 'שׂ', 'C': 'שׁ', 'T': 'ת',
}
FINAL = {'K': 'ך', 'M': 'ם', 'N': 'ן', 'P': 'ף', 'Y': 'ץ'}


def hebrew(cons, final):
    out = [HEBREW[c] for c in cons]
    if final and cons and cons[-1] in FINAL:
        out[-1] = FINAL[cons[-1]]
    return ''.join(out)


def write(name, header, rows):
    with open(os.path.join(INTER, name), 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(header)
        for r in rows:
            out.writerow([r.get(h, '') for h in header] if isinstance(r, dict) else r)


def bhsa_lexemes(path):
    api = Fabric(locations=path, silent='deep').load('lex gloss ls pdp language', silent='deep')
    F, L = api.F, api.L
    info = {}
    for lx in F.otype.s('lex'):
        if F.language.v(lx) != 'Hebrew':
            continue
        pdp = collections.Counter(F.pdp.v(w) for w in L.d(lx, 'word')).most_common(1)[0][0]
        info[F.lex.v(lx)] = {'gloss': F.gloss.v(lx), 'ls': F.ls.v(lx) or 'none', 'pdp': pdp}
    return info


def main():
    bhsa = bhsa_lexemes(sys.argv[1] if len(sys.argv) > 1 else BHSA)
    old_words = read_tsv(stage_path('words', 'p5'))
    own = {}
    for w in old_words:
        if w['lex']:
            own.setdefault(w['lex'], {'gloss': w['gloss'], 'ls': w['ls'], 'pdp': w['pdp']})
    header = list(dict.fromkeys(old_words[0].keys()))

    new_rows = collections.defaultdict(list)
    for r in read_tsv(os.path.join(ROOT, 'docs', 'new_words.tsv')):
        new_rows[r['inscription']].append(r)
    texts = [r for r in read_tsv(os.path.join(ROOT, 'docs', 'inscriptions.tsv'))
             if not r['src_book']]
    unknown = set(new_rows) - {r['inscription'] for r in texts}
    if unknown:
        sys.exit(f'docs/new_words.tsv: inscriptions not in docs/inscriptions.tsv: {unknown}')

    problems = []
    words, signs, sign_lines, extras = [], [], [], []
    new_lexemes = collections.Counter()
    word_n, sign_n = FIRST_WORD - 1, FIRST_SIGN - 1
    for ins in texts:
        name = ins['inscription']
        rows = new_rows.get(name)
        if not rows:
            problems.append(f'{name}: no words in docs/new_words.tsv')
            continue
        tokens = lines.parse(os.path.join(ROOT, 'source', 'lines', lines.file_name(name)))
        k = 0                                  # position in tokens

        def skip_continuations(k):
            while k < len(tokens) and tokens[k][0] == 'E' and tokens[k][2]:
                k += 1
            return k

        def current_line(k):
            for t in tokens[k:]:
                return t[2] if t[0] == 'L' else t[1]
            return tokens[-1][1]

        for wi, r in enumerate(rows):
            word_n += 1
            w = {h: '' for h in header}
            w['word'] = str(word_n)
            w['src_node'] = f'new{word_n}'
            # signs: between words only dividers, spaces, gaps, numerals and line ends
            if r['g_cons']:
                while k < len(tokens) and tokens[k][0] != 'L':
                    if tokens[k][0] in ('D', 'N'):    # only possible before the first word
                        problems.append(f'{name}: a divider or numeral before the first word')
                    k += 1
            first_line = current_line(k)
            if r['line'] and r['line'] != first_line:
                problems.append(f'{name} word {r["g_cons"]}: line {r["line"]} in '
                                f'new_words.tsv, {first_line} in the line file')
            if not r['g_cons']:
                sign_n += 1
                signs.append([sign_n, word_n, '', '', 'empty'])
                sign_lines.append([sign_n, name, first_line, 0, 0, 0, 0])
            for i, ch in enumerate(r['g_cons']):
                if i > 0:
                    k = skip_continuations(k)
                if k >= len(tokens) or tokens[k][0] != 'L':
                    problems.append(f'{name} word {r["g_cons"]}: the line file has no letter '
                                    f'{ch} here ({tokens[k] if k < len(tokens) else "end"})')
                    break
                _, letter, line, unc, kind = tokens[k]
                if letter != ch:
                    problems.append(f'{name} line {line} word {r["g_cons"]}: letter {letter} '
                                    f'in the line file')
                if kind == 'rem':
                    problems.append(f'{name} line {line}: {{ }} letters are not supported')
                sign_n += 1
                signs.append([sign_n, word_n, ch, hebrew(ch, False), 'cons'])
                sign_lines.append([sign_n, name, line, int(unc), int(kind == 'rec'),
                                   int(kind == 'cor'), int(kind == 'sup')])
                k += 1
            # trailer: empty if the next letter follows directly (or after a - line end)
            nxt = skip_continuations(k)
            attached = bool(r['g_cons']) and nxt < len(tokens) and tokens[nxt][0] == 'L' \
                or not r['g_cons']
            if attached:
                k = nxt
            w['g_suffix'] = w['g_suffix_utf8'] = '' if attached else ' '
            # final form at the end of a graphical word, but not on a fragment before a gap
            # (the word goes on in the lost text)
            before_gap = nxt < len(tokens) and tokens[nxt][0] == 'G'
            final = not attached and not (r['sp'] == 'unknown' and before_gap)
            if final and r['g_cons']:
                signs[-1][3] = hebrew(r['g_cons'][-1], True)
            if attached and wi + 1 == len(rows):
                problems.append(f'{name}: letters left after the last word')
            # dividers and numerals after the word, up to the next letter
            seen_div = False
            j = k
            while not attached and j < len(tokens) and tokens[j][0] != 'L':
                t = tokens[j]
                if t[0] == 'D':
                    # two dividers after a word only with lost text (a gap) between them
                    if seen_div:
                        problems.append(f'{name} line {t[1]}: two dividers after {r["g_cons"]}')
                    seen_div = True
                    extras.append([word_n, name, t[1], t[2], 'sep', ''])
                elif t[0] == 'G':
                    seen_div = False
                elif t[0] == 'N':
                    extras.append([word_n, name, t[1], t[2] or '$', 'num', int(t[3]) or ''])
                j += 1
            k = j
            # features
            g = r['g_cons']
            w.update({'g_cons': g, 'g_cons_utf8': hebrew(g, final), 'g_word': g,
                      'g_word_utf8': hebrew(g, final), 'language': ins['language']})
            for f in ('lex', 'sp'):
                w[f] = r[f]
            for f in NA_FEATURES:
                w[f] = r[f] or 'NA'
            sp, lex = r['sp'], r['lex']
            if not sp:
                problems.append(f'{name} word {g}: no sp')
            if lex:
                w['lex_utf8'] = hebrew(re.sub(r'[/\[=]', '', lex), True)
                known = own.get(lex) or bhsa.get(lex)
                if not known and not r['gloss']:
                    problems.append(f'{name} word {g}: lexeme {lex} is new and has no gloss')
                if not known:
                    new_lexemes[lex] += 1
                w['gloss'] = r['gloss'] or known['gloss']
                w['ls'] = known['ls'] if known else 'none'
                w['pdp'] = known['pdp'] if known else sp
            else:
                if sp != 'unknown':
                    problems.append(f'{name} word {g}: no lex')
                w['ls'] = 'none'
                w['pdp'] = sp
            prs = r['prs'] or ('absent' if sp in PRS_ABSENT else 'n/a')
            w['prs'] = prs
            if prs in PRS:
                surface = prs.rstrip('=')
                if not g.endswith(surface):
                    problems.append(f'{name} word {g}: does not end in its suffix {surface}')
                ps, nu, gn = PRS[prs]
                w.update({'prs_ps': ps, 'prs_nu': nu, 'prs_gn': gn, 'suffix_person': ps,
                          'suffix_number': nu, 'suffix_gender': gn, 'g_prs': '+' + surface,
                          'g_prs_utf8': '+' + hebrew(surface, True)})
            elif prs in ('absent', 'n/a'):
                w.update({f: 'NA' for f in ('prs_ps', 'prs_nu', 'prs_gn', 'suffix_person',
                                            'suffix_number', 'suffix_gender')})
            else:
                problems.append(f'{name} word {g}: unknown prs {prs}')
            words.append(w)
        left = [t for t in tokens[k:] if t[0] == 'L']
        if left:
            problems.append(f'{name}: letters after the last word: '
                            f'{"".join(t[1] for t in left)}')

    if problems:
        print('PROBLEMS:')
        for p in problems:
            print('  ' + p)
        sys.exit(1)

    sign_header = ['sign_node', 'word', 'sign', 'sign_utf8', 'type']
    line_header = ['sign_node', 'inscription', 'line', 'unc', 'rec', 'cor', 'sup']
    extra_header = ['after_word', 'inscription', 'line', 'mark', 'type', 'unc']
    write('words_new.tsv', header, words)
    write('signs_new.tsv', sign_header, signs)
    write('sign_lines_new.tsv', line_header, sign_lines)
    write('extras_new.tsv', extra_header, extras)

    old = {kind: read_tsv(stage_path(kind, 'p5')) for kind in ('signs', 'lines', 'dividers')}
    write('words_p6.tsv', header, old_words + words)
    write('signs_p6.tsv', sign_header, old['signs'] + signs)
    write('sign_lines_p6.tsv', line_header, old['lines'] + sign_lines)
    write('extras_p6.tsv', extra_header,
          [dict(r, type='sep', unc='') for r in old['dividers']] + extras)

    print(f'texts: {len(texts)}; words: {len(words)}; signs: {len(signs)}; '
          f'dividers: {sum(e[4] == "sep" for e in extras)}; '
          f'numerals: {sum(e[4] == "num" for e in extras)}')
    print(f'fragments (sp unknown): {sum(w["sp"] == "unknown" for w in words)}')
    print(f'lexemes in neither the dataset nor the BHSA: {dict(new_lexemes)}')


if __name__ == '__main__':
    main()
