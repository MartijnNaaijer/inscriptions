# Feature documentation

The features of the dataset, by node type, with their values and how they differ from the
[BHSA](https://etcbc.github.io/bhsa/). Most word and object features are those of the BHSA, and
the BHSA documentation explains them in full; this page says only what is particular to the
inscriptions. Counts are for version 0.1.0.

## Node types

```
sign  <  word  <  phrase_atom, phrase, subphrase  <  clause_atom, clause  <  sentence_atom, sentence
                                                                          <  inscription  <  site
sign  <  line  <  inscription
```

| type | count | what |
|---|---|---|
| `site` | 9 | where the inscriptions were found (Jerusalem, Lachish, Arad, …) |
| `inscription` | 24 | one text; first section level below site |
| `line` | 275 | a line in Aḥituv's edition; the third section level |
| `sentence`, `sentence_atom`, `clause`, `clause_atom`, `phrase`, `phrase_atom`, `subphrase` | | as in the BHSA; only in the 17 texts with `annotation = syntax` |
| `verse`, `half_verse` | 72 | the verse division of `etcbc/extrabiblical` (kept, hidden in the TF app) |
| `word` | 1845 | a word in the BHSA sense: a pronominal suffix belongs to its host word |
| `sign` | 5576 | the slot type: a letter, a word divider, a numeral, or an empty sign |

Sections: site, inscription, line (`T.sectionFromNode` gives e.g. `('Arad', 'Arad 24', 13)`).

Two lines of Aḥituv hold only a gap (Ketef Hinnom I line 7, Deir ʿAlla II line 1). They have
no signs, so they have no node.

## Text formats

| format | features | example (Siloam 1) |
|---|---|---|
| `text-orig-full` (default) | `sign_utf8` `after_utf8` | `הנקבה. וזה. היה.` |
| `text-trans-full` | `sign` `after` | `HNQBH. WZH. HJH.` |
| `text-orig-plain` | word: `g_cons_utf8` `g_suffix_utf8` | without dividers and numerals |
| `text-trans-plain` | word: `g_cons` `g_suffix` | |
| `lex-orig-full` | word: `g_lex_utf8` `g_suffix_utf8` | empty for the texts with `annotation = morphology` |
| `lex-trans-full` | word: `lex` `g_suffix` | |

## site

### site
The site where the inscription was found, e.g. `Jerusalem`, `Kuntillet ʿAjrud`, `Dhiban`
(Mesha), `Deir ʿAlla`.

## inscription

### inscription
The name of the inscription. Ostraca keep their usual numbers (`Lachish 3`, `Arad 24`); the
Kuntillet ʿAjrud texts follow Aḥituv's headings (`Kuntillet ʿAjrud Pithos 1`, `Pithos 2a`,
`Pithos 2b`); `Deir ʿAlla I` and `II` are Aḥituv's combinations I and II.

### object
The kind of object: `ostracon`, `pithos`, `silver amulet`, `plaster`, `tunnel wall`,
`tomb façade`, `tomb wall`, `pillar in a burial cave`, `limestone tablet`, `stela`.

### language, languageISO
`Hebrew` (`hbo`), `Moabite` (`obm`, Mesha) or `Deir Alla` (no ISO code). On words, `language`
is the value of `etcbc/extrabiblical`, which is `Hebrew` for every word, also in Mesha and
Deir ʿAlla: use the inscription's `language`.

### date
The date of the inscription, in Aḥituv's words, e.g. `c. 700 BCE (age of Hezekiah)`. Empty for
Khirbet el-Qom 3 (not yet established).

### ahituv_page
The page in Shmuel Aḥituv, *Echoes from the Past: Hebrew and Cognate Inscriptions from the
Biblical Period* (Jerusalem: Carta, 2008) with the diplomatic transcription of the inscription.

### ref_kai
The number in Donner and Röllig, *Kanaanäische und aramäische Inschriften* (KAI), where there
is one, e.g. `189` (Siloam), `191B`.

### annotation
`syntax` (17 texts): text and annotation come from `etcbc/extrabiblical` 0.2, with phrases,
clauses and sentences. `morphology` (7 texts): added in this dataset (Royal Steward I and II,
Lachish 2, Arad 21, Arad 24, Khirbet el-Qom 3, Gezer); words with morphology, no syntax.

### src_book, src_chapter
For the texts of `etcbc/extrabiblical`: their book (`book@en`) and chapter there, e.g.
`Lachish`, `3`. Empty for the texts added in this dataset.

## line

### line
The line number in Aḥituv's edition. On ostraca written on both sides the numbers run on
from the obverse to the reverse, as in Aḥituv (Arad 24: 1–9 obverse, 12–20 reverse).

## sign

### sign, sign_utf8
A letter in ETCBC transcription (`>`, `B`, … `C` for שׁ, `F` for שׂ) and in Hebrew script. A
letter at the end of a graphical word has its final form in `sign_utf8` (ך ם ן ף ץ), as in
`g_cons_utf8`. A word divider has `.` (dot) or `|` (stroke, Mesha); a numeral its value (`50`)
or `$`. The elided article (`g_cons` empty) has one empty sign.

### type
| value | count | what |
|---|---|---|
| `cons` | 4772 | a letter |
| `sep` | 781 | a word divider. It belongs to no word; it follows the word before it |
| `empty` | 22 | the only sign of a word without letters (the elided article) |
| `num` | 1 | a numeral or measure sign (Arad 24, line 12), outside every word |

In the texts of `etcbc/extrabiblical`, numerals and measure signs are written out in letters
(e.g. `CLCH`); those letters have `sup = 1`.

### after, after_utf8
What follows the sign: the word's trailer (`g_suffix`, a space or nothing) on the last sign of
a word, or on the divider or numeral after it. So `T.text` gives `הנקבה. וזה.`.

### unc, rec, cor, sup
Flags from Aḥituv's marks, `1` or absent.

| flag | count | meaning |
|---|---|---|
| `unc` | 157 | the letter is damaged or uncertain (Aḥituv: a dot above the letter); also on the numeral in Arad 24 |
| `rec` | 461 | the letter is lost and restored: in brackets in Aḥituv, or lost in Aḥituv and supplied by `etcbc/extrabiblical` |
| `cor` | 1 | the scribe left the letter out and the editor restored it (Aḥituv `< >`; Khirbet el-Qom 3 line 3) |
| `sup` | 34 | the letter is not on the object: `etcbc/extrabiblical` writes out a numeral or measure sign, or completes an abbreviation (ב for בת) |

## word

The word features are those of the BHSA. Differences:

* The 7 texts with `annotation = morphology` have no morpheme features: `g_lex`, `g_pfm`,
  `g_vbs`, `g_vbe`, `g_nme`, `g_uvf` (and `_utf8`), `pfm`, `vbs`, `vbe`, `nme`, `uvf` and
  `number` are empty for their 209 words.
* Unidentified letters (in `etcbc/extrabiblical`) and fragments next to a gap (in the added
  texts) have `sp = pdp = unknown` and no `lex`.

### g_word, g_cons, g_suffix (and _utf8)
The word as written: `g_word` as in `etcbc/extrabiblical` (no vowels: it equals `g_cons`),
`g_cons` its consonants, `g_suffix` the trailer: a space, or nothing when the word is written
together with the next (`W`, `B`, `L`, `K`, `M`, the article). The joined signs of a word give
its `g_cons`.

### g_lex, g_pfm, g_vbs, g_vbe, g_nme, g_uvf, g_prs (and _utf8)
The morphemes of the graphical word, in the BHSA notation (`[`, `/`, `!J!`, `+K`, …). The `-` of
`etcbc/extrabiblical` for a morpheme written together with the next word is removed (the empty
`g_suffix` says the same).

### lex, lex_utf8, gloss
The lexeme in BHSA notation (`DBR/`, `>MR[`, `JHWH/`), mapped from the lexemes of
`etcbc/extrabiblical`; see `docs/lex_map.tsv` (the method of every mapping, and the new
lexemes). Lexemes that the BHSA does not have (mostly personal and place names) get a BHSA-style
form and a gloss in `docs/lex_map.tsv` or `docs/new_words.tsv`. `gloss` is the BHSA gloss of the
lexeme, or that new gloss.

### sp, pdp, ls
Part of speech, phrase-dependent part of speech and lexical set, with BHSA values; `unknown` is
added for unidentified letters.

### vs, vt, ps, nu, gn, st
Verbal stem, verbal tense, person, number, gender and state, with BHSA values (`etpe` occurs in
Deir ʿAlla).

### prs, prs_ps, prs_nu, prs_gn, suffix_person, suffix_number, suffix_gender
The pronominal suffix, as in the BHSA: in `etcbc/extrabiblical` a suffix is a word of its own;
here it is merged into its host. `prs` codes the consonants of the suffix (`H` 3fs, `H=` 3ms
written with ה, `K` 2ms, `J` 1cs, …), `absent` (nouns, verbs, prepositions … without one) or
`n/a`. Two spellings that the Hebrew Bible does not have are added: `KJ` and `WH`.

### pfm, vbs, vbe, nme, uvf
Values of the morphemes, as in the BHSA.

### number
The number of the word in its book of `etcbc/extrabiblical`.

### language
See above under inscription.

## phrase, phrase_atom, subphrase, clause, clause_atom, sentence, sentence_atom

Features and edges as in the BHSA and in `etcbc/extrabiblical`: `typ`, `function`, `rela`,
`det`, `code`, `tab`, `txt`, `domain`, `kind`, `dist`, `dist_unit`, `is_root`,
`mother_object_type`, `number`, and the edges `mother`, `functional_parent` and
`distributional_parent`. Differences from the source:

* Phrases and phrase atoms that held only a suffix are gone; the phrase that now holds the
  suffix has the BHSA function: `Pred` + `Objc` → `PreO`, a participle + `Objc` → `PtcO`, an
  infinitive + `Subj` → `PreS`. Rectum subphrases of a suffix are gone too.
* `function = Unkn` (not in the BHSA): phrases of unidentified letters, as in the source.
* `number` of phrases and clauses is renumbered after these changes.

## verse, half_verse

### verse, label
The verse number and label of `etcbc/extrabiblical` (e.g. `LACH 03,01`). Kept for reference;
for citation use inscription and line.
