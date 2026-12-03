"""Phase 3: word level to BHSA conventions.

Reads intermediate/words.tsv and intermediate/objects.tsv (Phase 1) and docs/lex_map.tsv
(03a_lex_map.py), and writes
    intermediate/words_p3.tsv     the words after the changes below
    intermediate/objects_p3.tsv   the objects, with suffix-only objects removed
    intermediate/changes_p3.tsv   every change: word or object, feature, old, new, reason

Changes:
1. Pronominal suffixes. In the source a suffix is a word of its own (ls = sffx). In the BHSA
   it belongs to its host word. Each suffix word is merged into the word before it:
   g_word and g_cons get its letters, g_suffix and g_suffix_utf8 become its trailer, and
   prs, g_prs, g_prs_utf8, prs_ps/nu/gn and suffix_person/number/gender describe it.
   prs follows the BHSA codes: the consonants of the suffix, with = to tell homonyms apart
   (H 3fs, H= 3ms; K 2ms, K= 2fs). A suffix without a letter (g_word *) gets g_prs +, as in
   the BHSA (>LJ, PNJ, JMJ).
   Words without a suffix get prs absent (adjv, inrg, intj, prep, subs, verb) or n/a (others),
   as in the BHSA.
2. Objects that consist only of suffix words disappear: the rectum subphrases (rela rec) and
   the phrases and phrase atoms of an object or subject suffix. The function of the phrase
   that now holds the suffix changes as in the BHSA: Pred + Objc -> PreO, a participle
   (PreC) + Objc -> PtcO, Pred + Subj (infinitive) -> PreS. Edges to and from removed objects
   and words are dropped.
3. Lexemes: lex as in docs/lex_map.tsv (BHSA format), lex_utf8 from it, and a new feature
   gloss. Placeholders (lex =, unidentified letters) get lex '' and sp/pdp unknown.
4. The source marks a morpheme that is written together with the next word with a '-'
   (W-, /-, [-). The BHSA has no such mark: the word's empty trailer says the same. The '-'
   is removed from g_lex, g_nme, g_vbe, g_uvf, g_pfm and g_vbs.
5. Hebrew script: g_word_utf8 and g_cons_utf8 are rebuilt from g_word and g_cons, with a
   final form only at the end of a graphical word (where the trailer is not empty).
6. lexeme_count is 0 for every word in the source and is dropped. number (the word's number
   in its source book) is renumbered after the merge.

Usage:
    python programs/03_morphology.py
"""

import collections
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTER = os.path.join(ROOT, 'intermediate')
LEX_MAP = os.path.join(ROOT, 'docs', 'lex_map.tsv')

EDGES = ['mother', 'functional_parent', 'distributional_parent']
PRS_ABSENT_SP = {'adjv', 'inrg', 'intj', 'prep', 'subs', 'verb'}
DASH_FEATURES = ['g_lex', 'g_nme', 'g_vbe', 'g_uvf', 'g_pfm', 'g_vbs']
DROPPED_WORD_FEATURES = ['lexeme_count']

HEBREW = {
    '>': 'א', 'B': 'ב', 'G': 'ג', 'D': 'ד', 'H': 'ה', 'W': 'ו', 'Z': 'ז', 'X': 'ח',
    'V': 'ט', 'J': 'י', 'K': 'כ', 'L': 'ל', 'M': 'מ', 'N': 'נ', 'S': 'ס', '<': 'ע',
    'P': 'פ', 'Y': 'צ', 'Q': 'ק', 'R': 'ר', 'F': 'שׂ', 'C': 'שׁ', 'T': 'ת',
}
FINAL = {'K': 'ך', 'M': 'ם', 'N': 'ן', 'P': 'ף', 'Y': 'ץ'}

# (consonants of the suffix, person, number, gender) -> BHSA prs code
PRS_CODE = {
    ('K', 'p2', 'sg', 'm'): 'K', ('K', 'p2', 'sg', 'f'): 'K=',
    ('J', 'p1', 'sg', 'unknown'): 'J', ('', 'p1', 'sg', 'unknown'): 'J',
    ('NJ', 'p1', 'sg', 'unknown'): 'NJ',
    ('H', 'p3', 'sg', 'f'): 'H', ('H', 'p3', 'sg', 'm'): 'H=',
    ('W', 'p3', 'sg', 'm'): 'W', ('HW', 'p3', 'sg', 'm'): 'HW',
    ('HM', 'p3', 'pl', 'm'): 'HM', ('M', 'p3', 'pl', 'm'): 'M',
    ('KM', 'p2', 'pl', 'm'): 'KM', ('NW', 'p1', 'pl', 'unknown'): 'NW',
}
# Spellings that the BHSA does not have; the code is the spelling, and it is logged.
PRS_NOT_IN_BHSA = {
    ('KJ', 'p2', 'sg', 'm'): 'KJ',
    ('WH', 'p3', 'sg', 'm'): 'WH',
}


def hebrew(cons, final):
    out = [HEBREW[c] for c in cons]
    if final and cons and cons[-1] in FINAL:
        out[-1] = FINAL[cons[-1]]
    return ''.join(out)


def read_tsv(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))


def write_tsv(path, header, rows):
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(header)
        for r in rows:
            out.writerow([r.get(h, '') for h in header] if isinstance(r, dict) else r)


def expand(ranges):
    out = []
    for part in ranges.split(','):
        a, _, b = part.partition('-')
        out.extend(range(int(a), int(b or a) + 1))
    return out


def ranges(numbers):
    parts = []
    start = prev = numbers[0]
    for n in numbers[1:]:
        if n == prev + 1:
            prev = n
            continue
        parts.append(f'{start}-{prev}' if start != prev else f'{start}')
        start = prev = n
    parts.append(f'{start}-{prev}' if start != prev else f'{start}')
    return ','.join(parts)


def main():
    words = read_tsv(os.path.join(INTER, 'words.tsv'))
    objects = read_tsv(os.path.join(INTER, 'objects.tsv'))
    lex_map = {(r['src_lex'], r['sp']): r for r in read_tsv(LEX_MAP)}

    changes = []
    problems = []

    def change(kind, ident, feature, old, new, reason):
        if old != new:
            changes.append((kind, ident, feature, old, new, reason))

    # ---- 1. merge suffixes
    kept = []
    removed_words = {}          # src_node of a suffix word -> src_node of its host
    host_of_word = {}           # word number of a suffix word -> word number of its host
    for w in words:
        if w['ls'] != 'sffx':
            w['merged'] = ''
            kept.append(w)
            continue
        host = kept[-1]
        if host['g_suffix'] != '':
            problems.append(f'suffix word {w["word"]} is not attached to word {host["word"]}')
            continue
        if host['in_verse'] != w['in_verse']:
            problems.append(f'suffix word {w["word"]} is in another verse than its host')
        if host['prs'] not in ('n/a', 'absent'):
            problems.append(f'word {host["word"]} gets a second suffix')
        surface = '' if w['g_word'] == '*' else w['g_cons']
        key = (surface, w['ps'], w['nu'], w['gn'])
        if key in PRS_CODE:
            code = PRS_CODE[key]
        elif key in PRS_NOT_IN_BHSA:
            code = PRS_NOT_IN_BHSA[key]
            changes.append(('word', host['word'], 'prs', '', code,
                            f'suffix spelling {surface} not in the BHSA'))
        else:
            problems.append(f'no prs code for suffix word {w["word"]}: {key}')
            continue
        reason = f'suffix word {w["word"]} ({w["g_word"]}, lex {w["lex"]}) merged'
        new = {
            'g_word': host['g_word'] + surface,
            'g_cons': host['g_cons'] + w['g_cons'],
            'g_suffix': w['g_suffix'], 'g_suffix_utf8': w['g_suffix_utf8'],
            'prs': code,
            'g_prs': '+' + surface, 'g_prs_utf8': '+' + hebrew(surface, True),
            'prs_ps': w['ps'], 'prs_nu': w['nu'], 'prs_gn': w['gn'],
            'suffix_person': w['ps'], 'suffix_number': w['nu'], 'suffix_gender': w['gn'],
        }
        for f, v in new.items():
            change('word', host['word'], f, host.get(f, ''), v, reason)
            host[f] = v
        host['merged'] = (host['merged'] + ',' if host['merged'] else '') + w['src_node']
        removed_words[w['src_node']] = host['src_node']
        host_of_word[w['word']] = host['word']
        changes.append(('word', w['word'], '*', w['g_word'], '', f'merged into word {host["word"]}'))

    for w in kept:
        if w['merged']:
            continue
        target = 'absent' if w['sp'] in PRS_ABSENT_SP else 'n/a'
        if w['prs'] != target:
            w['prs'] = target      # not logged one by one: a convention, see the docstring
        w['g_prs'] = ''
        w['g_prs_utf8'] = ''

    # ---- 3. lexemes
    for w in kept:
        m = lex_map.get((w['lex'], w['sp']))
        if m is None:
            problems.append(f'word {w["word"]}: lexeme {w["lex"]} ({w["sp"]}) not in lex_map')
            continue
        if m['method'] == 'placeholder':
            change('word', w['word'], 'lex', w['lex'], '', 'unidentified letters')
            change('word', w['word'], 'sp', w['sp'], 'unknown', 'unidentified letters')
            change('word', w['word'], 'pdp', w['pdp'], 'unknown', 'unidentified letters')
            w['lex'], w['sp'], w['pdp'], w['lex_utf8'], w['gloss'] = '', 'unknown', 'unknown', '', ''
            continue
        change('word', w['word'], 'lex', w['lex'], m['lex'], f'lex_map: {m["method"]}')
        w['lex'] = m['lex']
        w['lex_utf8'] = hebrew(re.sub(r'[/\[=]', '', m['lex']), True)
        w['gloss'] = m['gloss']

    # ---- 4. dashes
    for w in kept:
        for f in DASH_FEATURES:
            if '-' in w[f]:
                # a merged host had its - before the suffix; otherwise the word must be
                # attached to the next one
                if w['g_suffix'] != '' and not w['merged']:
                    problems.append(f'word {w["word"]}: {f} {w[f]} has - but the word is not '
                                    f'attached to the next one')
                w[f] = w[f].replace('-', '')

    # ---- 5. Hebrew script
    utf8_changed = 0
    for w in kept:
        final = w['g_suffix'] != ''
        for f, src in (('g_cons_utf8', 'g_cons'), ('g_word_utf8', 'g_word')):
            new = hebrew(w[src], final)
            if new != w[f] and not w['merged']:
                utf8_changed += 1
                change('word', w['word'], f, w[f], new, 'final form only at the end of a '
                                                     'graphical word')
            w[f] = new

    # ---- 6. number, lexeme_count
    per_book = collections.Counter()
    for w in kept:
        per_book[w['in_book']] += 1
        w['number'] = str(per_book[w['in_book']])

    # ---- 2. objects
    removed_set = set(removed_words)
    word_by_src = {w['src_node']: w for w in kept}
    host_phrase = {}
    for o in objects:
        if o['otype'] == 'phrase':
            for n in expand(o['words']):
                host_phrase[str(n)] = o
    new_objects = []
    removed_objects = {}
    for o in objects:
        ws = [str(n) for n in expand(o['words'])]
        left = [n for n in ws if n not in host_of_word]
        if left:
            if len(left) != len(ws):
                o['words'] = ranges([int(n) for n in left])
            new_objects.append(o)
            continue
        removed_objects[o['src_node']] = o
        changes.append(('object', o['src_node'], '*', f'{o["otype"]} {o["typ"]} {o["function"]} '
                        f'{o["rela"]}'.strip(), '', 'consisted only of suffix words'))
        if o['otype'] != 'phrase' or o['function'] not in ('Objc', 'Subj'):
            continue
        host = host_of_word[ws[0]]
        hp = host_phrase[host]
        hw = next(w for w in kept if w['word'] == host)
        old = hp['function']
        if o['function'] == 'Objc' and old == 'Pred':
            new = 'PreO'
        elif o['function'] == 'Objc' and old == 'PreC' and hw['vt'] in ('ptca', 'ptcp'):
            new = 'PtcO'
        elif o['function'] == 'Subj' and old == 'Pred':
            new = 'PreS'
        else:
            problems.append(f'phrase {hp["src_node"]} ({old}) gets a {o["function"]} suffix: '
                            f'no BHSA function decided')
            continue
        change('object', hp['src_node'], 'function', old, new,
               f'{o["function"]} suffix of word {host} merged into this phrase'
               + (f' (rela {o["rela"]} of the suffix phrase is lost)' if o['rela'] not in ('', 'NA') else ''))
        hp['function'] = new

    # edges
    gone = removed_set | set(removed_objects)
    for rows, kind, ident in ((kept, 'word', 'word'), (new_objects, 'object', 'src_node')):
        for r in rows:
            for e in EDGES:
                if not r.get(e):
                    continue
                targets = r[e].split(',')
                left = [t for t in targets if t not in gone]
                if len(left) != len(targets):
                    change(kind, r[ident], e, r[e], ','.join(left),
                           'target removed (suffix word or suffix-only object)')
                    r[e] = ','.join(left)

    if problems:
        print('PROBLEMS:')
        for p in problems:
            print('  ' + p)
        sys.exit(1)

    # ---- write
    word_header = [h for h in words[0] if h not in DROPPED_WORD_FEATURES]
    word_header.insert(word_header.index('lex_utf8') + 1, 'gloss')
    word_header.append('merged')
    write_tsv(os.path.join(INTER, 'words_p3.tsv'), word_header, kept)
    write_tsv(os.path.join(INTER, 'objects_p3.tsv'), list(objects[0]), new_objects)
    write_tsv(os.path.join(INTER, 'changes_p3.tsv'),
              ['kind', 'id', 'feature', 'old', 'new', 'reason'], changes)

    removed_types = collections.Counter(o['otype'] for o in removed_objects.values())
    print(f'words: {len(words)} -> {len(kept)} ({len(removed_words)} suffixes merged)')
    print(f'objects removed: {dict(removed_types)}')
    print(f'phrase functions changed: '
          f'{dict(collections.Counter((c[3], c[4]) for c in changes if c[2] == "function"))}')
    print(f'lexemes: {len(set(w["lex"] for w in kept))} different; '
          f'utf8 forms changed outside merged words: {utf8_changed}')
    print(f'changes logged: {len(changes)}')
    print('all checks passed')


if __name__ == '__main__':
    main()
