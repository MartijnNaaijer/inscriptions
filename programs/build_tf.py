"""Build Text-Fabric from the intermediate files.

Reads, for a stage (default: the latest; --stage p1 for the unchanged Phase 1 data)
    intermediate/words*.tsv        words (Phase 1, or Phase 3: words_p3.tsv)
    intermediate/objects*.tsv      objects
    intermediate/signs*.tsv        Phase 2a, for the same stage
    intermediate/inscriptions.tsv  Phase 2
    intermediate/sign_lines_p5.tsv, dividers_p5.tsv   Phase 5 (stage p5)
    intermediate/sign_lines_p6.tsv, extras_p6.tsv     Phase 6 (stage p6: p5 and the texts
                                                      that are not in etcbc/extrabiblical)
and writes a Text-Fabric dataset with signs as slots:

    sign  <  word  <  phrase_atom, phrase, subphrase, clause_atom, clause,
                      sentence_atom, sentence, half_verse, verse  <  inscription  <  site
    sign  <  line  <  inscription                                    (stage p5)

The source's book and chapter are replaced by site and inscription. The words are put in the
order of intermediate/inscriptions.tsv. Every feature of the source is kept, apart from the
book/chapter features (the source book and chapter of an inscription are in src_book and
src_chapter).

From stage p5 on, the sections are site, inscription and line (Aḥituv's lines). Each word
divider of Aḥituv becomes a sign of its own, of type sep (sign '.' or '|'), right after the
word it follows; it belongs to the line, inscription and site, not to a word. The signs get the
flags unc, rec, cor and sup. Before p5 the third section level is the source's verse.

From stage p6 on, a numeral or measure sign of a text that is not in etcbc/extrabiblical is a
sign of type num (sign: its value, or $), placed like a divider: after the word before it,
outside every word. The texts of Phase 6 have words but no phrases, clauses or sentences
(inscription feature annotation: morphology; the others: syntax).

Usage:
    python programs/build_tf.py [--stage p1|p3|p4|p5|p6] [--version X.Y.Z] [output folder]
        default output: intermediate/tf_dev (latest stage), intermediate/tf_dev_<stage> (others);
        with --version: a release, in tf/X.Y.Z, with that version in the metadata
"""

import collections
import csv
import os
import sys

from tf.fabric import Fabric

from common import LATEST, has, stage_arg, stage_path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTER = os.path.join(ROOT, 'intermediate')
DEFAULT_OUT = os.path.join(INTER, 'tf_dev')
VERSION = 'dev'

# Object types below inscription, from largest to smallest, as in the source.
SOURCE_TYPES = ['verse', 'half_verse', 'sentence', 'sentence_atom', 'clause', 'clause_atom',
                'phrase', 'phrase_atom', 'subphrase']
DROPPED_TYPES = ['book', 'chapter']
# Object features that only repeated the dropped book/chapter.
DROPPED_FEATURES = {'book', 'book@en', 'chapter'}
EDGES = ['mother', 'functional_parent', 'distributional_parent']
INT_FEATURES = {'code', 'dist', 'lexeme_count', 'number', 'tab', 'verse', 'src_chapter',  # 0.2
                'line', 'unc', 'rec', 'cor', 'sup', 'ahituv_page'}
FLAGS = ['unc', 'rec', 'cor', 'sup']
# Text features where an empty string is a real value (the elided article has g_word '').
EMPTY_IS_VALUE = {'g_word', 'g_word_utf8', 'g_suffix', 'g_suffix_utf8'}

INSCRIPTION_FEATURES = ['inscription', 'object', 'language', 'languageISO', 'ref_kai',
                        'ahituv_page', 'date', 'annotation', 'src_book', 'src_chapter']

META = {
    '': {
        'name': 'inscriptions',
        'title': 'Northwest Semitic inscriptions: Hebrew, Moabite and Deir Alla',
        'version': VERSION,
        'source': 'etcbc/extrabiblical version 0.2 (ETCBC, MQL by Constantijn Sikkel); '
                  'converted to TF by Martijn Naaijer and Dirk Roorda',
        'project': 'CACCHT, based on work done in the SynVar project at the ETCBC (2013-2017)',
        'license': 'Creative Commons Attribution-NonCommercial 4.0 International License',
        'licenseUrl': 'https://creativecommons.org/licenses/by-nc/4.0/',
    },
    'otext': {
        'sectionTypes': 'site,inscription,verse',
        'sectionFeatures': 'site,inscription,verse',
        'fmt:text-orig-full': '{sign_utf8}{after_utf8}',
        'fmt:text-trans-full': '{sign}{after}',
        'fmt:text-orig-plain': 'word#{g_cons_utf8}{g_suffix_utf8}',
        'fmt:text-trans-plain': 'word#{g_cons}{g_suffix}',
        'fmt:lex-orig-full': 'word#{g_lex_utf8}{g_suffix_utf8}',
        'fmt:lex-trans-full': 'word#{lex}{g_suffix}',
    },
    'otype': {'valueType': 'str'},
    'oslots': {'valueType': 'int'},
    'sign': {'description': 'letter, in ETCBC transcription; empty for a word without letters'},
    'sign_utf8': {'description': 'letter, in Hebrew script (final forms as in g_cons_utf8)'},
    'type': {'description': 'kind of sign: cons (consonant), empty (word without letters), '
                            'sep (word divider: . a dot, | a stroke), num (numeral or measure '
                            'sign, outside the words; sign: its value, or $)'},
    'after': {'description': 'what follows the sign: the word trailer (g_suffix) on the last '
                             'sign of a word or on the divider after it, else empty'},
    'line': {'description': 'line number in Aḥituv, Echoes from the Past (2008)'},
    'unc': {'description': '1 if the letter is damaged or uncertain (Aḥituv: dot above)'},
    'rec': {'description': '1 if the letter is lost and restored (Aḥituv: in brackets, or lost '
                           'in Aḥituv and restored in etcbc/extrabiblical)'},
    'cor': {'description': '1 if the scribe omitted the letter and the editor restored it '
                           '(Aḥituv: < >)'},
    'sup': {'description': '1 if the letter is not written on the object: etcbc/extrabiblical '
                           'writes out a numeral or measure sign, or completes an abbreviation'},
    'after_utf8': {'description': 'as after, in Hebrew script (g_suffix_utf8)'},
    'gloss': {'description': 'English gloss of the lexeme: from the BHSA, or (new lexemes) '
                             'from docs/lex_map.tsv or docs/new_words.tsv'},
    'site': {'description': 'site where the inscription was found'},
    'inscription': {'description': 'name of the inscription'},
    'object': {'description': 'kind of object the inscription is on'},
    'languageISO': {'description': 'ISO 639-3 code of the language of the inscription'},
    'ref_kai': {'description': 'number in KAI (Donner and Röllig)'},
    'ahituv_page': {'description': 'page in Aḥituv, Echoes from the Past (2008) with the '
                                   'diplomatic transcription of the inscription'},
    'date': {'description': 'date of the inscription'},
    'annotation': {'description': 'syntax: from etcbc/extrabiblical 0.2, with phrases, clauses '
                                  'and sentences; morphology: added in this dataset, words only'},
    'src_book': {'description': 'book (book@en) in etcbc/extrabiblical 0.2'},
    'src_chapter': {'description': 'chapter in etcbc/extrabiblical 0.2'},
}


def read_tsv(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))


def value(feature, raw):
    if raw == '' and feature not in EMPTY_IS_VALUE:
        return None
    return int(raw) if feature in INT_FEATURES else raw


def expand(ranges):
    out = []
    for part in ranges.split(','):
        a, _, b = part.partition('-')
        out.extend(range(int(a), int(b or a) + 1))
    return out


def main():
    stage, args = stage_arg(sys.argv[1:])
    default_out = DEFAULT_OUT if stage == LATEST else f'{DEFAULT_OUT}_{stage}'
    if '--version' in args:
        i = args.index('--version')
        version = args[i + 1]
        del args[i:i + 2]
        META['']['version'] = version
        default_out = os.path.join(ROOT, 'tf', version)
    out_dir = os.path.abspath(args[0] if args else default_out)

    words = {r['word']: r for r in read_tsv(stage_path('words', stage))}
    objects = read_tsv(stage_path('objects', stage))
    signs = read_tsv(stage_path('signs', stage))
    inscriptions = read_tsv(os.path.join(INTER, 'inscriptions.tsv'))
    with_lines = has('lines', stage)
    sign_line = {}       # sign_node -> row of sign_lines_p5.tsv
    extras_after = collections.defaultdict(list)   # word -> signs after it outside words
    if with_lines:
        sign_line = {r['sign_node']: r for r in read_tsv(stage_path('lines', stage))}
        if has('extras', stage):
            extra_rows = read_tsv(stage_path('extras', stage))
        else:
            extra_rows = [dict(r, type='sep', unc='') for r in read_tsv(stage_path('dividers',
                                                                                    stage))]
        for r in extra_rows:
            extras_after[r['after_word']].append(r)
        missing = [s['sign_node'] for s in signs if s['sign_node'] not in sign_line]
        if missing:
            sys.exit(f'{len(missing)} signs without a line, e.g. {missing[:5]}')
        META['otext']['sectionTypes'] = 'site,inscription,line'
        META['otext']['sectionFeatures'] = 'site,inscription,line'

    # ---- order of the words: by inscription
    def words_of(ins):
        # Phase 1 numbers; merged suffixes (Phase 3) no longer exist
        return [str(w) for w in range(int(ins['first_word']), int(ins['last_word']) + 1)
                if str(w) in words]

    word_order = []
    for ins in inscriptions:
        word_order.extend(words_of(ins))
    assert sorted(word_order, key=int) == sorted(words, key=int), 'words missing or doubled'

    # ---- slots
    signs_of_word = collections.defaultdict(list)
    for s in signs:
        signs_of_word[s['word']].append(s)
    slot = 0
    slots_of_word = {}
    extras_of_word = {}                    # word -> the divider and numeral slots after it
    line_of_slot = {}                      # slot -> (inscription, line)
    nodeFeatures = collections.defaultdict(dict)
    otype = {}
    for w in word_order:
        ss = signs_of_word[w]
        first = slot + 1
        extras = extras_after.get(w, [])
        for i, s in enumerate(ss):
            slot += 1
            otype[slot] = 'sign'
            nodeFeatures['sign'][slot] = s['sign']
            nodeFeatures['sign_utf8'][slot] = s['sign_utf8']
            nodeFeatures['type'][slot] = s['type']
            last = i == len(ss) - 1
            # the trailer goes to the divider after the word; before a numeral it stays
            trailer = last and (not extras or extras[0]['type'] != 'sep')
            nodeFeatures['after'][slot] = words[w]['g_suffix'] if trailer else ''
            nodeFeatures['after_utf8'][slot] = words[w]['g_suffix_utf8'] if trailer else ''
            if with_lines:
                r = sign_line[s['sign_node']]
                line_of_slot[slot] = (r['inscription'], r['line'])
                for f in FLAGS:
                    if r[f] == '1':
                        nodeFeatures[f][slot] = 1
        slots_of_word[w] = list(range(first, slot + 1))
        extra_slots = []
        for i, x in enumerate(extras):
            slot += 1
            otype[slot] = 'sign'
            nodeFeatures['sign'][slot] = x['mark']
            nodeFeatures['sign_utf8'][slot] = x['mark']
            nodeFeatures['type'][slot] = x['type']
            last = i == len(extras) - 1
            nodeFeatures['after'][slot] = words[w]['g_suffix'] if last else ''
            nodeFeatures['after_utf8'][slot] = words[w]['g_suffix_utf8'] if last else ''
            if x['unc'] == '1':
                nodeFeatures['unc'][slot] = 1
            line_of_slot[slot] = (x['inscription'], x['line'])
            extra_slots.append(slot)
        if extra_slots:
            extras_of_word[w] = extra_slots
    max_slot = slot

    def all_slots(ws):
        """The slots of the words, with the dividers and numerals after them."""
        return [s for w in ws for s in slots_of_word[w] + extras_of_word.get(w, [])]

    # ---- non-slot nodes, by type from large to small
    node = max_slot
    oslots = {}
    src_to_node = {}     # source node -> new node (words and objects)

    def new_node(kind, slots):
        nonlocal node
        node += 1
        otype[node] = kind
        oslots[node] = frozenset(slots)
        return node

    # sites and inscriptions
    site_slots = collections.OrderedDict()
    for ins in inscriptions:
        ws = words_of(ins)
        site_slots.setdefault(ins['site'], []).extend(all_slots(ws))
    for site, ss in site_slots.items():
        n = new_node('site', ss)
        nodeFeatures['site'][n] = site
    for ins in inscriptions:
        ws = words_of(ins)
        n = new_node('inscription', all_slots(ws))
        for f in INSCRIPTION_FEATURES:
            v = value(f, ins[f])
            if v is not None:
                nodeFeatures[f][n] = v

    # lines, in the order of their first slot
    if with_lines:
        line_slots = collections.OrderedDict()
        for s in range(1, max_slot + 1):
            line_slots.setdefault(line_of_slot[s], []).append(s)
        for (ins, line), ss in line_slots.items():
            if ss != list(range(ss[0], ss[-1] + 1)):
                sys.exit(f'{ins} line {line} is not contiguous')
            n = new_node('line', ss)
            nodeFeatures['line'][n] = int(line)

    # source objects, in the order of their first word in the new order
    position = {w: i for i, w in enumerate(word_order)}
    object_features = [f for f in objects[0] if f not in ('src_node', 'otype', 'words')
                       and f not in EDGES and f not in DROPPED_FEATURES]
    by_type = collections.defaultdict(list)
    for o in objects:
        if o['otype'] in DROPPED_TYPES:
            continue
        ws = [str(w) for w in expand(o['words'])]
        by_type[o['otype']].append((min(position[w] for w in ws), o, ws))
    for kind in SOURCE_TYPES:
        for _, o, ws in sorted(by_type[kind], key=lambda x: (x[0], -len(x[2]))):
            n = new_node(kind, [s for w in ws for s in slots_of_word[w]])
            src_to_node[o['src_node']] = n
            for f in object_features:
                v = value(f, o[f])
                if v is not None:
                    nodeFeatures[f][n] = v

    # words
    word_features = [f for f in next(iter(words.values()))
                     if f not in ('word', 'src_node', 'merged') and not f.startswith('in_')
                     and f not in EDGES]
    for w in word_order:
        r = words[w]
        n = new_node('word', slots_of_word[w])
        src_to_node[r['src_node']] = n
        for f in word_features:
            v = value(f, r[f])
            if v is not None:
                nodeFeatures[f][n] = v

    # ---- edges
    edgeFeatures = collections.defaultdict(dict)
    missing = collections.Counter()
    for rows in (objects, words.values()):
        for r in rows:
            if r['src_node'] not in src_to_node:
                continue
            n = src_to_node[r['src_node']]
            for e in EDGES:
                if not r.get(e):
                    continue
                targets = set()
                for t in r[e].split(','):
                    if t in src_to_node:
                        targets.add(src_to_node[t])
                    else:
                        missing[e] += 1
                if targets:
                    edgeFeatures[e][n] = targets
    if missing:
        sys.exit(f'edges to nodes that do not exist: {dict(missing)}')

    nodeFeatures['otype'] = otype
    edgeFeatures['oslots'] = oslots

    present = set(nodeFeatures) | set(edgeFeatures)
    # metadata only for features with data (an empty column such as date gets no file)
    metaData = {k: v for k, v in META.items() if k in ('', 'otext') or k in present}
    for f in list(nodeFeatures) + list(edgeFeatures):
        md = dict(metaData.get(f, {}))
        md.setdefault('valueType', 'int' if f in INT_FEATURES or f == 'oslots' else 'str')
        metaData[f] = md
    for f in edgeFeatures:
        if f != 'oslots':
            metaData[f].setdefault('description', 'edge, as in etcbc/extrabiblical 0.2')

    TF = Fabric(locations=out_dir, silent='deep')
    good = TF.save(nodeFeatures=dict(nodeFeatures), edgeFeatures=dict(edgeFeatures),
                   metaData=metaData)
    if not good:
        sys.exit('TF.save failed')

    # ---- load and check
    TF = Fabric(locations=out_dir, silent='deep')
    api = TF.loadAll(silent='deep')
    F, L, T = api.F, api.L, api.T
    n_words = len(F.otype.s('word'))
    assert n_words == len(words), f'{n_words} words'
    assert len(F.otype.s('sign')) == len(signs) + sum(map(len, extras_of_word.values()))
    if with_lines:
        for s in F.otype.s('sign'):
            assert len(L.u(s, 'line')) == 1, f'sign {s} is in {len(L.u(s, "line"))} lines'
    for w in F.otype.s('word'):
        spelled = ''.join(F.sign.v(s) for s in L.d(w, 'sign'))
        assert spelled == (F.g_cons.v(w) or ''), f'word {w}: {spelled} vs {F.g_cons.v(w)}'
    counts = collections.Counter(F.otype.v(n) for n in api.N.walk())
    print(f'written to {out_dir}')
    for kind, c in sorted(counts.items(), key=lambda x: x[1]):
        print(f'  {kind}: {c}')
    first = F.otype.s('inscription')[0]
    third = 'line' if with_lines else 'verse'
    print(T.sectionFromNode(L.d(first, third)[0]), T.text(first)[:80])
    print('all checks passed')


if __name__ == '__main__':
    main()
