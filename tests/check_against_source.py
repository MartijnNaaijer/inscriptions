"""Compare a built TF dataset with etcbc/extrabiblical 0.2.

For the Phase 1 stage (build with --stage p1, into intermediate/tf_dev_p1), every word and
object must carry exactly the features and edges it had in the source; only book/chapter are
replaced by site/inscription. Phase 3 changes are checked by tests/check_phase3.py. Matching goes through the word sequence: the n-th word of an inscription
is the n-th word of its source chapter.

Usage:
    python tests/check_against_source.py [built tf folder] [source tf folder]
"""

import collections
import os
import sys

from tf.fabric import Fabric

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW = os.path.join(ROOT, 'intermediate', 'tf_dev_p1')
SRC = os.path.join(os.path.dirname(ROOT), 'extrabiblical', 'tf', '0.2')
SKIP = {'otype', 'oslots', 'otext', 'book', 'book@en', 'chapter', 'g_prs', 'g_prs_utf8'}
EDGES = ['mother', 'functional_parent', 'distributional_parent']


def load(path):
    TF = Fabric(locations=path, silent='deep')
    return TF, TF.loadAll(silent='deep')


def main():
    new_path = sys.argv[1] if len(sys.argv) > 1 else NEW
    src_path = sys.argv[2] if len(sys.argv) > 2 else SRC
    nTF, n = load(new_path)
    sTF, s = load(src_path)

    # word mapping through inscriptions <-> source chapters
    chapters = {}
    for b in s.F.otype.s('book'):
        for c in s.L.d(b, 'chapter'):
            chapters[(s.Fs('book@en').v(b), s.F.chapter.v(c))] = c
    word_map = {}
    for ins in n.F.otype.s('inscription'):
        c = chapters[(n.F.src_book.v(ins), n.F.src_chapter.v(ins))]
        nw, sw = n.L.d(ins, 'word'), s.L.d(c, 'word')
        assert len(nw) == len(sw), f'{n.F.inscription.v(ins)}: {len(nw)} vs {len(sw)} words'
        word_map.update(zip(nw, sw))

    # object mapping: same type, same words
    def key(api, node, wmap=None):
        ws = api.L.d(node, 'word')
        return (api.F.otype.v(node), tuple(wmap[w] for w in ws) if wmap else tuple(ws))

    src_objects = collections.defaultdict(list)
    for o in s.N.walk():
        if s.F.otype.v(o) not in ('word', 'book', 'chapter'):
            src_objects[key(s, o)].append(o)
    node_map = dict(word_map)
    for o in n.N.walk():
        if n.F.otype.v(o) in ('word', 'sign', 'site', 'inscription'):
            continue
        cands = src_objects[key(n, o, word_map)]
        # identical spans of the same type (nested subphrases) are matched in order
        assert cands, f'no source object for {n.F.otype.v(o)} {o}'
        node_map[o] = cands.pop(0)
    leftover = sum(len(v) for k, v in src_objects.items()
                   if v and all(sw in word_map.values() for sw in k[1]))
    assert leftover == 0, f'{leftover} source objects not matched'

    # features and edges
    problems = collections.Counter()
    features = [f for f, o in sTF.features.items()
                if not o.isEdge and not f.startswith('__') and f not in SKIP
                and s.Fs(f) is not None]
    for nn, sn in node_map.items():
        for f in features:
            sv = s.Fs(f).v(sn)
            nv = n.Fs(f).v(nn) if n.Fs(f) else None
            if sv != nv and not (sv in ('', None) and nv in ('', None)):
                problems[f] += 1
        for e in EDGES:
            st = set(s.Es(e).f(sn) or [])
            nt = {node_map[t] for t in (n.Es(e).f(nn) or [])}
            if st != nt:
                problems[e] += 1

    print(f'compared {len(word_map)} words and {len(node_map) - len(word_map)} objects '
          f'on {len(features)} features and {len(EDGES)} edges')
    if problems:
        print('DIFFERENCES:', dict(problems))
        sys.exit(1)
    print('identical to the source')


if __name__ == '__main__':
    main()
