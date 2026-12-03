# About the dataset

## Sources

* **Text and linguistic annotation** of 17 texts: version 0.2 of the ETCBC's
  [extrabiblical](https://github.com/etcbc/extrabiblical) dataset (the MQL database of the
  ETCBC, delivered by Constantijn Sikkel in 2019). This annotation was made during the SynVar
  project at the Eep Talstra Centre for Bible and Computer (ETCBC), Vrije Universiteit
  Amsterdam (2013–2017).
* **Lines, word dividers and the state of the letters**: Shmuel Aḥituv, *Echoes from the Past:
  Hebrew and Cognate Inscriptions from the Biblical Period* (Jerusalem: Carta, 2008). Aḥituv's
  diplomatic transcriptions are in `source/lines/`.
* **Seven added texts** (Royal Steward I and II, Lachish 2, Arad 21, Arad 24, Khirbet el-Qom 3,
  Gezer): the letters are Aḥituv's; words and morphology were drafted from the annotated
  inscriptions and the [BHSA](https://github.com/ETCBC/bhsa) and reviewed by hand against
  Aḥituv's translations and notes (`docs/new_words.tsv`).
* **Lexemes and glosses**: the BHSA (version 2021).

## The texts

| site | inscriptions |
|---|---|
| Jerusalem | Siloam, Royal Steward I, Royal Steward II, Ketef Hinnom I, Ketef Hinnom II |
| Lachish | Lachish 2, 3, 4, 5, 6 |
| Arad | Arad 1, 2, 21, 24, 40 |
| Mesad Hashavyahu | Mesad Hashavyahu |
| Khirbet el-Qom | Khirbet el-Qom 3 |
| Gezer | Gezer |
| Kuntillet ʿAjrud | Pithos 1, Pithos 2a, Pithos 2b |
| Dhiban | Mesha (Moabite) |
| Deir ʿAlla | Deir ʿAlla I, Deir ʿAlla II |

Metadata for every text (object, language, date, page in Aḥituv, KAI number, source book and
chapter) are in `docs/inscriptions.tsv` and on the `inscription` nodes.

## Changes from etcbc/extrabiblical 0.2

The text of 0.2 is kept letter for letter. Changed:

1. **Structure.** Signs are the slots. Books and chapters are replaced by sites and
   inscriptions; Aḥituv's lines are added as the third section level. The verse division of
   0.2 is kept but hidden.
2. **BHSA conventions for words.** Pronominal suffixes are merged into their host word (with
   `prs`, `g_prs` and the suffix features), lexemes are mapped to the BHSA (`docs/lex_map.tsv`),
   `gloss` is added, and the `-` that marks a morpheme written together with the next word is
   removed.
3. **Syntax.** Phrases and phrase atoms that held only a suffix are removed, and the phrase of
   the host gets the BHSA function (`PreO`, `PtcO`, `PreS`).
4. **Epigraphy.** Word dividers are signs of their own (type `sep`), and the letters have the
   flags `unc`, `rec`, `cor` and `sup`, from Aḥituv. Where Aḥituv reads differently from 0.2,
   0.2 is kept; the 22 differences are listed in `docs/ahituv_differences.tsv`.
5. **Seven texts** that 0.2 does not have are added, with morphology but no syntax
   (`annotation = morphology`).

## How it is made

The programs in `programs/` build the dataset from the 0.2 TF files, step by step; every step
writes its result, and a log of its changes, to `intermediate/`. The order:

```
01_extract  02a_signs --stage p1  03a_lex_map  03_morphology  02a_signs  04_syntax
02_sections  05_align  06_new_texts  02_sections  build_tf --version X.Y.Z
```

(`06a_draft_morphology.py` drafts the morphology of new texts; `05_render_pages.py` renders the
pages of Aḥituv used for the transcriptions.) The checks in `tests/check_*.py` run on the
build; `tests/test_general.py` (pytest) runs on the release in `tf/`.

## Credits

Converted and extended by Martijn Naaijer, as part of
[CACCHT](https://caccht.github.io). The ETCBC annotation of 0.2 was made in the SynVar project
(2013–2017); the TF version of `etcbc/extrabiblical` is by Martijn Naaijer and Dirk Roorda.
