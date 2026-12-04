# Inscriptions: Hebrew, Moabite and Deir ʿAlla inscriptions in Text-Fabric

<img src="images/caccht-logo.png" alt="CACCHT logo" height="200">

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24815984.svg)](https://doi.org/10.5281/zenodo.24815984) [![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC_BY--NC_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc/4.0/)

This dataset is based on work that was done during the SynVar project at the Eep Talstra
Centre for Bible and Computer ([ETCBC](https://etcbc.nl)), Vrije Universiteit Amsterdam
(2013–2017). The text and its linguistic annotation come from version 0.2 of the ETCBC's
[extrabiblical](https://github.com/etcbc/extrabiblical) dataset.

This is a [Text-Fabric](https://github.com/annotation/text-fabric) dataset of 24 inscriptions
from the Iron Age: 22 in Hebrew, the Mesha stela (Moabite) and the two plaster texts from
Deir ʿAlla. It follows the conventions of the
[BHSA](https://github.com/ETCBC/bhsa), so that the inscriptions can be searched and compared
with the Hebrew Bible with the same queries:

* **signs** are the slots: letters, word dividers and numerals, with flags for damaged,
  restored, scribally omitted and supplied letters;
* **lines** follow the edition of Shmuel Aḥituv, *Echoes from the Past* (Carta, 2008);
* **words** have BHSA morphology: lexemes, glosses, part of speech, verbal stem and tense,
  person, number, gender, state and pronominal suffixes;
* **phrases, clauses and sentences**, as in the BHSA, for the 17 texts of
  `etcbc/extrabiblical`. Seven more texts (Royal Steward I and II, Lachish 2, Arad 21, Arad 24,
  Khirbet el-Qom 3, the Gezer tablet) have words and morphology, but no syntax yet.

| site | inscriptions |
|---|---|
| Jerusalem | Siloam, Royal Steward I and II, Ketef Hinnom I and II |
| Lachish | Lachish 2, 3, 4, 5, 6 |
| Arad | Arad 1, 2, 21, 24, 40 |
| Mesad Hashavyahu | Mesad Hashavyahu |
| Khirbet el-Qom | Khirbet el-Qom 3 |
| Gezer | Gezer |
| Kuntillet ʿAjrud | Pithos 1, Pithos 2a, Pithos 2b |
| Dhiban | Mesha |
| Deir ʿAlla | Deir ʿAlla I and II |

## Documentation

* [Feature documentation](docs/feature_documentation.md): node types, sections, text formats,
  and every feature with its values and its differences from the BHSA.
* [About](docs/about.md): sources, changes from `etcbc/extrabiblical`, how the dataset is made.
* [docs/inscriptions.tsv](docs/inscriptions.tsv): metadata of every inscription;
  [docs/lex_map.tsv](docs/lex_map.tsv): the lexemes and their mapping to the BHSA;
  [docs/ahituv_differences.tsv](docs/ahituv_differences.tsv): where Aḥituv reads differently
  from `etcbc/extrabiblical`; [docs/new_words.tsv](docs/new_words.tsv): the morphology of the
  seven added texts.

## Get started

Install Text-Fabric (`pip install 'text-fabric[all]'`) and start the browser:

```
tf MartijnNaaijer/inscriptions
```

or work in a Jupyter notebook:

```python
from tf.app import use
A = use('MartijnNaaijer/inscriptions')
```

The data are downloaded to `text-fabric-data` in your home directory. Examples:

```python
# the text of a line
A.search('''
inscription inscription=Siloam
  line line=1
''')

# every verb in the qal perfect, with its inscription and line
results = A.search('''
word sp=verb vs=qal vt=perf
''')
A.table(results, end=10)

# letters that Aḥituv marks as damaged or uncertain
A.search('sign unc=1')
```

For an introduction to Text-Fabric queries, see the BHSA tutorials
[start](https://nbviewer.jupyter.org/github/etcbc/bhsa/blob/master/tutorial/start.ipynb) and
[search](https://nbviewer.jupyter.org/github/etcbc/bhsa/blob/master/tutorial/search.ipynb).

## Use of the dataset

You can use the dataset freely for research and education, under the
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) license (see
[LICENSE.md](LICENSE.md)). Please refer to it as:

Martijn Naaijer (2026). *Inscriptions: Hebrew, Moabite and Deir ʿAlla inscriptions in
Text-Fabric* (version 0.1.0). CACCHT. https://doi.org/10.5281/zenodo.24815985

The DOI [10.5281/zenodo.24815984](https://doi.org/10.5281/zenodo.24815984) always refers to
the latest version.

## The CACCHT project: Creating Annotated Corpora of Classical Hebrew Text

This dataset is developed as part of the [CACCHT project](https://caccht.github.io), a
collaboration of Christian Canu Højgaard, Martijn Naaijer, Martin Ehrensvärd, Robert Rezetko,
Oliver Glanz, Willem van Peursen and Aren Wilson-Wright. The goal of CACCHT is to prepare and
publish ancient Semitic texts digitally that can be used for research.

## Versions

* 0.1.0 (December 2026): first release. 17 texts of `etcbc/extrabiblical` 0.2 with BHSA
  morphology and syntax, signs as slots, lines, word dividers and letter flags from Aḥituv;
  seven added texts with morphology.

## Repository

* `tf/`: the dataset, one folder per version
* `app/`: the Text-Fabric app (display settings)
* `docs/`: documentation and the hand-made tables the build reads
* `source/lines/`: Aḥituv's diplomatic transcriptions, one file per inscription
* `programs/`: the conversion, step by step (see [About](docs/about.md))
* `intermediate/`: the results and change logs of each step
* `tests/`: `check_*.py` for the build, `test_general.py` (pytest) for the release
