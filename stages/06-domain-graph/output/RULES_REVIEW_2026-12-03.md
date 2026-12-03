# Review of the `resolve` rules R1–R8 (stage 06)

**This is Claude's review, not owner approval.** It recommends; it decides nothing. `GATE.md` stays PENDING until the owner ticks it.

Reviewed: `shared/nych3/taxonomy/resolve.py` (R1–R6, R8) and `shared/nych3/taxonomy/build.py` (R7), at commit 9e57ae2. The same two files are byte-identical in the owner's working copy at a51fcf9.

## Summary

| Rule | Recommendation | One-line reason |
|---|---|---|
| R1 even spread over a term's links | **Accept with change** | A generic word with one link ("ordered", "reviewed", "fill") counts fully and outranks the decisive word. Multiply by term specificity, from the Zipf score already stored. |
| R2 rank by distinct terms, then evidence | **Accept as is** | Sound, and it matches the approved "shared parent of the matched nodes" (B23). The bad rankings seen trace back to R1, R6, R7 and R8. Counting only expert and intermediate terms was tried and made results worse. |
| R3 competency = largest tier share | **Accept with change** | Everyday words are in every text, so experts get labelled novice. It went wrong on 4 of 6 expert texts. Label "expert" when expert terms are at least 20% of the matched terms, otherwise use the largest share. |
| R4 ties at the cut are kept | **Accept as is** (plus a small extension) | This is the approved D4 tie policy. Apply the same policy to techniques and TOTE loops: they currently use a plain `LIMIT`, and the loop query has no order at all. |
| R5 single words with Zipf ≥ 5.0 are not evidence | **Accept with change** | The cut is reasonable, but plurals get round it ("minutes" → "minute"), and "The court ruled that the law was unconstitutional." comes back unresolved. Apply the cut to the word as written. Let these words supply context (R8) instead of discarding them. |
| R6 plurals | **Accept with change** | The approved B27 rule scores a plural at 0.80; R6 gives it full weight. Dropping -es is tried first, so "states" → "stat", "eyes" → "ey", "acres" → "acr" (53 common words go wrong). When both forms are Terms they are merged ("glasses" + "glass" → glass manufacturing). Possessives never match ("plaintiff's"). |
| R7 profession words → home industries (≥ 10%, in build.py) | **Accept with change** | The idea is right: it is the only way "teeth" reaches dentistry. But 360 of 1,664 home-industry links are silently dropped because BLS codes (9991–9993, 4450, 3320 …) are not NAICS nodes, and 79 occupations lose all of them. Cashiers lose grocery stores. |
| R8 word sense from the other words | **Accept with change** | Links at different levels never agree (sector 54 vs subsector 541), so "paralegal" is thrown out of a legal sentence. `off_context` merges two separate decisions. Professions get no sense choice ("batter" → mixing-machine operators next to "pitcher"). |

**What blocks acceptance:** nothing here needs an owner decision before the fixes. All of them are code changes inside rules the owner has already asked for (see the owner positions below). Two things should happen before the gate is ticked:
1. The R6 and R7 defects are bugs, not matters of taste: the wrong -es singulars, R5 being bypassed through plurals, possessives, and the dropped BLS codes. Fix them and re-run.
2. `GATE.md` lists only "R1–R5" plus the plural decision. R6, R7 and R8 also need a checkbox, and R7 lives in `build.py`, not `resolve.py`.

## How this was tested

- No built graph exists on this machine: `shared/data/tote.kuzu` is absent in both clones, and a full `build` (spaCy, about 4 minutes) was judged too heavy for 11 GB RAM and a 79%-full `/tmp`.
- Instead I wrote an in-memory stand-in for the Kùzu connection. It loads the committed D4 vocabulary, the glossary and the OEWS table, and builds term → domain and term → profession links with `build.py`'s own functions: `home_industries` (R7), the sole-6-digit mapping, `most_specific` (A) and `tier`. Zipf comes from wordfreq, as in the build; I used the existing test venv `~/.cache/nkg-test-venv`, which has kuzu and wordfreq. The real `resolve()` from the repo then runs unchanged against it.
- Result: 88,158 Terms, 2,125 NAICS nodes, 1,016 professions and 58,800 term-profession links. These match the counts in CONTEXT.md.
- **Missing from the stand-in:**
  - O*NET task-statement words (B1, needs spaCy);
  - CIP study areas, techniques and TOTE loops (these need the fetched xlsx/zip inputs);
  - NAICS nodes that occur in neither D4 file. The vocabulary covers all 2,125, so this gap is empty in practice.

  Numbers on the real graph will differ in detail; the failure mechanisms are in the code and do not depend on these gaps.
- Repo unit tests: `tests/nych3/test_taxonomy.py`, 10 passed.
- Harness scripts, temporary and not in the repo, are in the session scratchpad under `harness/`: `fakegraph.py`, `run.py`, `ctx.py`, `variant.py`. `variant.py` applies the recommended R1, R3, R6 and R8 changes side by side, so the "after" results below are measured, not guessed.

Notation below: `input → output (why wrong)`. Sector numbers are NAICS codes.

## Owner positions that bind this review (from mg8-model-builder `icm/MG8PK`)

- **D4 (approved, catalog v3.5):**
  - no LLM; ranked multi-label evidence; `unresolved domain` when nothing resolves;
  - an exact match scores 1.0, a one-to-three-letter suffix difference 0.80–0.85, and 0.75 or below means unresolved;
  - "A tie keeps every tied domain as a possible root and does not prune either one." OWNER_QUESTIONS lists the tie policy as approved and not to be asked again.
- **B27 (approved 2026-12-02, blanket, Claude default):** plurals "s" and "es" count as suffix differences, scored 0.80. B26 sets the score inside the 80–85% band at 0.80.
- **B23 / B24 (approved 2026-12-02, blanket):** a request's domain is the shared parent of its matched nodes, and the top level is the NAICS sectors. With no shared parent, every matched node is kept as a tied root.
- **Competency:**
  - owner, 2026-11-19: "competency is determined by vernacular. expert uses expert terms novice uses novice terms";
  - its purpose is "to prune all problemspace that is not relevant to the user";
  - B34 (approved 2026-12-02): the rule of thumb is the Zipf bands of `d4-domain-vocabulary.v1`.
- **A20 / A21 / A22 (approved 2026-12-02):** an object not obviously related to the current domain implies a domain or subject change; "unrelated" is measured by D4 lookup; an inferred change is "recorded as evidence only".
- **CONTEXT.md:**
  - owner, 2026-11-23: "yes add plurals" (R6);
  - owner, 2026-11-23: "yes do A and B" (R7);
  - owner, 2026-11-23: "use the other words it works for humans" (R8).

---

## R1 — evidence spread evenly over a term's links

**What it does.** Each matched word gives one point, split equally across every domain (and, separately, every profession) it is linked to.

**Tests**

| Input | Output | Why it is wrong |
|---|---|---|
| "The pharmacist counted the pills and printed the label." | Top sectors: Construction 23, Other Services 81, Manufacturing; Health and Retail are absent | "counted", "printed" and "label" have one or two links each, so each counts 0.5–1.0. "pharmacist" has two links and counts 0.5 each. |
| "The physicians ordered blood analyses." | Top sector Retail Trade 44-45; top profession Parts Salespersons | "ordered" has one link, so it counts 1.0 and beats "physicians", which is spread over 7 links. |
| "The attorney reviewed the patient chart …" | Top profession Agricultural Engineers (s = 1.0), Lawyers third (0.5) | "reviewed" has a single profession link, so it gets full weight. |
| "Dentists fill cavities." | Mining 21 and Construction 23 rank above Health 62 | "fill" and "cavity" (drywall) each have one link. "dentists" is spread over its dental links (doubled by R6 merging). |
| "Auscultation revealed bilateral rales, tachycardia and hepatomegaly …" | Steel Investment Foundries; First-Line Supervisors of Passenger Attendants | The only word that matched is "consistent", which has one link and so counts 1.0. The medical vocabulary is thin (open item 4). |

**Failure.** R1 measures how many links a word has, not how specific the word is to a field. A common verb that happens to appear in one domain's vocabulary gets the strongest vote. The build stores a `weight` (tf-idf, OEWS share), but `resolve` ignores it.

**Recommendation: accept with change.** Multiply each link's share by a specificity factor taken from the Zipf score already on the Term. I tested `min(3, max(0.25, 5 − zipf))`: an expert word counts about 2–3, a word near Zipf 5 counts 0.25.

**Measured with the change (plus the R6 and R8 fixes):**
- "physicians ordered blood analyses" → Health 62 first;
- "attorney … doctor … surgeon" → Lawyers is the top profession and Agricultural Engineers is gone;
- "oncologist reviewed … closed the file" → Health 62 at s = 2.37, Education at 0.82.

**Still wrong after the change:** "Dentists fill cavities" (Construction 1.11 vs Health 1.01). The cause is data: the only "cavity" in the graph is drywall.

---

## R2 — rank by number of distinct supporting words, then by summed evidence

**What it does.** A domain backed by more different words beats one backed by fewer, whatever their weights. Evidence only breaks ties.

**Tests**

| Input | Output | Comment |
|---|---|---|
| "concrete plaintiff summary judgment" (unit test) | Sector 54 (2 terms) beats 23 (1 term) | Correct. |
| "The torque converter, crankshaft and camshaft were replaced during the transmission overhaul." | Other Services 81 (4 terms) > Manufacturing (3) > Retail (2) | Correct: repair. |
| "The welder fabricated a steel beam for the bridge." | Manufacturing (4) > Construction (3) | Defensible. |
| "The bank approved my loan and mortgage." | Finance 52 (2) > Real Estate 53 | Correct. |
| "The geologist logged the core samples and wrote the summary." | Mining 21 (2) first | Correct. The subsector list, however, is led by Postal Service 491 at n = 1, because of "summary" plus R1. |

**Failures.** None that belong to R2 itself. When R2 picks wrongly, the supporting words were wrong: a wrong sense kept by R8, a wrong singular from R6, or a noisy R7 link.

I also tried counting only expert and intermediate words in the "distinct words" key. It made results worse: "physicians" (Zipf 4.04, novice tier) stopped counting and Health dropped to third. Many decisive nouns (doctor, surgeon, lawyer, physicians) are novice-tier.

**Recommendation: accept as is.** R2 is consistent with B23 (the domain is the shared parent of the matched nodes).

---

## R3 — competency = the tier with the largest share of matched words

**What it does.** It counts matched words per tier (expert / intermediate / novice by Zipf band) and labels the text with the tier that has the most.

**Tests** (current label → label under the proposed rule)

| Input | Current | Proposed |
|---|---|---|
| "The anesthesiologist titrated propofol … laparoscopic cholecystectomy." | expert | expert |
| "The paralegal drafted a deposition transcript for the plaintiff." | **intermediate** (expert 0.25) | expert |
| "The welder fabricated a steel beam for the bridge." | **novice** (expert 0.2) | expert |
| "The torque converter, crankshaft and camshaft … overhaul." | **intermediate** (expert 0.29) | expert |
| "The radiographer adjusted the collimator before the fluoroscopy." | **expert + novice tie** | expert |
| "The sommelier decanted the vintage and described its tannins." | expert | expert |
| "My car makes a funny noise when I brake." | intermediate + novice tie | intermediate + novice tie |
| "I need a lawyer because my landlord kept my deposit." | novice | novice |
| "My tooth hurts when I drink something cold." | novice | novice |
| "We went fishing on the lake and caught some trout." | novice | novice |

**Failures**

1. Every text carries everyday words, so "largest share" can only say "expert" when nearly every matched word is rare. In practice an expert who writes normal sentences is labelled novice or intermediate. Four of the six expert texts are mislabelled. The owner's rule of thumb is the opposite: "expert uses expert terms". A novice does not produce "crankshaft" or "deposition".
2. Shares include words that R8 set aside and wrong R6 singulars. For example, "acres" → "acr" counts as an *expert* term in "The farmer bought ten acres."

**Recommendation: accept with change.**
- Label **expert** when expert-tier words are at least 20% of the matched words. Otherwise label with the largest share, as now.
- Keep publishing the shares.
- Exclude words in `off_context`.

With this rule, 6 of 6 expert texts are labelled expert and none of the 4 novice texts is promoted to expert. The 20% figure is my proposal: the owner left "the exact rule of thumb" open, and B34 fixed only the bands.

---

## R4 — ties at the cut-off are all kept

**What it does.** If several items tie at position k, all of them are returned rather than cutting arbitrarily.

**Tests**
- "The plaintiff moved for summary judgment." → sectors 54 and 92 tied, both kept. Correct: law is both a private practice and a court function.
- "Patient presents with dyspnea …" → 5 industries tied at 0.2, all kept.
- "Optometrists prescribe lenses." → 13 professions tied.
- "The welder …" → 15 industries tied.
- "The tooth hurts / gums" query → competency "intermediate + novice" tie kept.

**Failures**
- Tie lists can be long, but that is the approved policy ("does not prune either one").
- Gap: R4 is not applied to techniques and TOTE loops. `techniques` uses `ORDER BY n DESC, id LIMIT $k`, so ties at the cut are dropped alphabetically. `tote_loops` uses `LIMIT $k` with **no ORDER BY**, so which loops come back is not deterministic.

**Recommendation: accept as is** (owner-approved D4 tie policy). Extend it to techniques and loops: order loops, and keep ties at the cut.

---

## R5 — single words with everyday Zipf ≥ 5.0 are not evidence

**What it does.** Very common single words ("for", "good", "car", "school") are ignored; phrases are always kept.

**Tests**

| Input | Output | Comment |
|---|---|---|
| "The plaintiff asked for summary judgment." (unit test) | "for" ignored | Correct. |
| "The court ruled that the law was unconstitutional." | **unresolved domain** | "court" 5.41 and "law" 5.46 are dropped, and nothing else matches. |
| "I took my car to the shop because the engine was making noise." | Machine Shops and Industrial Launderers lead | "car" (5.45) is dropped; it was the decisive word. |
| "The church choir sang at the funeral." | Transit 485 (hearses) tied with Religious Organizations | "church" (5.16) is dropped. |
| "The meeting lasted forty minutes." | Court, Municipal, and License Clerks | "minutes" (5.31) should be ignored. R6 turns it into "minute" (4.98), which gets through. |

**Measured:**
- 684 single-word Terms are never usable at the 5.0 cut. Of these, 49 point to a single sector (e.g. police, college, league, gold); most are junk such as "even", "right" and "great". The cut cleans out real noise.
- 11 plural spellings bypass the cut through R6: times → tim, states → stat, games → gam, eyes → ey, parents, rules, products, sales, fans, towards, minutes.
- At a 5.5 cut only 148 words would be ignored, and car, law, court, bank and church would come back.

**Recommendation: accept with change.**
- Keep 5.0, but judge it on the **word as written**, before any plural reduction. This fixes the bypass.
- Let the excluded words still count as *context* in R8, without adding to the count or the evidence. "court" and "law" then help choose a sense without driving the ranking.
- If the owner prefers simpler, raise the cut to 5.5. That is a judgement call, and the threshold is still a proposal (GATE.md).

---

## R6 — plurals (open item 2)

**What it does.** If a phrase's last word ends in -ies/-es/-s (4+ letters, not -ss), it also tries the singular. It uses the first singular that is a Term, gives it full weight, and when the written form is also a Term it merges both forms' links.

**Tests**

| Input | Output | Why it is wrong |
|---|---|---|
| "Dentists treat cavities" / "Plaintiffs filed for summary judgments." | dentist, cavity, plaintiff, summary judgment | Correct; this is what the owner asked for. |
| "My eyes hurt." | "ey" → Agriculture 11 | -es is dropped before -s; "ey" is a junk Term. |
| "Several states passed the statute." | "stat" → Scientific R&D, Colleges | Same cause. |
| "The farmer bought ten acres." | "acr", counted as an **expert** term | Same cause; it also skews R3. |
| "She needs new glasses to read." | Top sector Manufacturing (glass manufacturing) | "glasses" and "glass" are both Terms and their links are merged. |
| "He lifted weights to build stronger arms." | Aircraft Service Attendants; arms and arm merged | Same merge. |
| "The meeting lasted forty minutes." | Court clerks | R5 bypass, see R5. |
| "Counsel moved … the plaintiff's affidavit." / "The hospital's lawyer …" | "plaintiff's" and "hospital's" never match | The word pattern keeps the possessive 's as part of the word. |
| "electrician" | Theatre glossary only (Arts 71) | "electricians" (→ Building Equipment Contractors) is a plural-only Term. Singular text cannot reach it, since R6 only works plural → singular. There are 1,330 plural-only single-word Terms. |

**Measured.** In the 60,000 most common English words, 53 -es plurals map to the -es-drop form when the -s-drop form is the real word: times, states, games, eyes, dates, hopes, acres, tones, vines, cafes, surges …

The current unit test enshrines the wrong order: `singulars("statutes") == ["statut", "statute"]`.

**Recommendation: accept with change.**
1. Drop "-es" only after s, x, z, ch, sh (boxes, dishes, churches, buses). Otherwise drop "-s". Keep -ies → -y.
2. **Use the written form when it is a Term**, and do not merge in the singular. Lexical plurals keep their own sense: glasses, arms, minutes, goods.
3. Score a plural match at **0.80**, per approved B27 and B26. At the moment it has full weight.
4. Apply R5 to the written form (see R5).
5. Strip a trailing possessive 's / s' before matching.
6. At build time, give each Term a singular key. Then singular text can also reach plural-only Terms such as "electricians", "matrices" and "blowtorches".

**Answer to open item 2 (plural matching).** Keep plural matching; the owner said "yes add plurals". Adopt the six changes above as the decision. With 1–4 applied (measured in the variant):
- "glasses" no longer goes to glass manufacturing;
- "forty minutes" comes back unresolved instead of court clerks;
- "eyes", "states" and "acres" reach their real singulars.

D4's other suffix variants (-ing, -ion, -ed, -er at 0.80–0.85) and the "0.75 or below → unresolved domain" floor are not implemented in `resolve` at all. They are out of scope for R6, but should be listed as a known gap against the approved D4 rule.

---

## R7 — profession words linked to the profession's home industries (in `build.py`)

**What it does.** Every word from a profession's vocabulary is also linked to each 4-digit NAICS industry that employs at least 10% of that profession (BLS OEWS). If none reaches 10%, the largest is used.

**Tests**
- "Dentists fill cavities" / "The dentist found cavities in two teeth." → Offices of Dentists 621210 is reached through Dentists, General (90% in 6212). Correct. This is the owner's "B", and it works.
- "The cashier scanned the groceries at the register." → top subsector **Gasoline Stations 457**; Grocery Retailers is absent.
  - Cashiers' largest home industry is BLS code `4450` (27.8%). That code is not a NAICS node, so the link is silently dropped.
- "The surgeon closed the incision …" → "closed" is linked to Elementary Schools, Security Services and Outpatient Care.
  - The source is the vocabularies of "Healthcare Support Workers, All Other", "Security Guards" and other catch-all occupations, copied onto their home industries.
- "cashier" → Automobile Dealers and Other Personal Services, through Parking Attendants' vocabulary.

**Measured (in the stand-in)**
- R7 creates 79,458 of 138,196 term-domain links (57%). 20,559 of them carry novice-tier words, and 3,504 come from "All Other" occupations.
- 360 of 1,664 home-industry pairs are dropped because the BLS code is not a NAICS node: 9991/9992/9993 (federal, state and local government, 234 pairs), and BLS aggregates ending in 0 (`4450`, `3320`, `5220`, `3270`, `4240` …).
- 79 occupations lose *every* home industry.

**Recommendation: accept with change.**
1. Map the BLS codes: 9991–9993 → NAICS 92 (or the matching 92x subsector), and `xxx0` → the 3-digit subsector `xxx`. The real build has the same `if d in domains` guard, so this is a bug there too.
2. Copy only expert and intermediate words, plus phrases. Leave out novice single words such as "closed" and "reviewed".
3. Skip "All Other" catch-all occupations, or require their share to be at least 25%.

The 10% cut itself is reasonable; leave it as is.

---

## R8 — word sense from the other words (`in_context`)

**What it does.** For each word, it looks at the areas (the subsector, or the sector when the link is at sector level) that the *other* words point to.
- It keeps only the links that agree with them.
- If the word agrees with nothing while two or more other words share an area, it is set aside as off-context.
- Otherwise the word keeps all its links.

Professions use the same procedure, with each profession as its own area.

**Tests (traced with `ctx.py`)**

| Input | Output | Why it is wrong |
|---|---|---|
| "The dentist found cavities in two teeth." | cavity (drywall) set aside; Offices of Dentists | Correct; the owner's own example. |
| "The plaintiffs' attorneys filed motions." | Sector 54 first, legal sense of "motions" kept | Correct. |
| "The paralegal drafted a deposition transcript for the plaintiff." | **"paralegal" set aside** | "plaintiff", "deposition" and "transcript" link at sector level (54, 92), while "paralegal" links at subsector 541. Area "54" ≠ "541", so they never agree, and the most decisive word in the sentence is discarded. |
| "Counsel moved for an interlocutory appeal …" | counsel keeps 54 but loses 922; appeal keeps 92 | Same level mismatch (922 vs 92). The profession list is **Baristas**, from "appeal". |
| "The pitcher threw a curveball and the batter struck out." | Professions tied: Athletes and Mixing and Blending Machine Operators | Profession context uses the profession itself as the area, so no two words ever agree and no sense is chosen. |
| "I think my tooth hurts and my gums are bleeding, should I see a dentist?" | **Manufacturing 31-33 ranks above Health 62** | "tooth" (toothpaste and soap manufacturing) and "gum" (gum chemicals) agree with each other on 325. Any single agreeing word is enough, so two wrong senses support each other. |
| "The surgeon closed the incision …" / "The attorney reviewed …" | `off_context` lists "closed" / "reviewed" | "closed" was set aside only for professions and still counts in domains. "reviewed" was set aside only for domains and still drives the profession list (Agricultural Engineers). The output merges the two decisions into one list. |
| "The hospital's lawyer filed a malpractice lawsuit against the surgeon." | "malpractice" and "lawsuit" set aside; "surgeon" read as 541 (veterinarians) | Subsector 541 lumps law, veterinary, engineering and IT together. "lawsuit" fails the level match (54 vs 541). |

**Recommendation: accept with change** (the approach is the owner's).
1. **Cross-level agreement:** two areas agree when one is the other or an ancestor of it (54 agrees with 541; 92 agrees with 922).
2. **Finer context inside sector 54** and any other sector that has only one subsector: use the 4-digit industry group there, so legal 5411 ≠ veterinary 5419.
3. **Professions take their context from the domains:** keep a profession link only if one of its home industries (R7/OEWS) is among the kept domain areas.
4. **Report** `off_context_domains` and `off_context_professions` separately, and exclude them from competency (R3).
5. Per approved A20–A22, an off-context word is *evidence of a possible domain or subject change*. Keep its links in the output, under that name, instead of only listing the word.

**Measured with 1, 3 and 4 applied:**
- the paralegal sentence keeps "paralegal", and Paralegals and Legal Assistants appears;
- pitcher/batter → Athletes only;
- "Baristas" is gone;
- the tooth/gums/dentist sentence → Health 62 first, with Dentists and Dental Hygienists;
- "Agricultural Engineers" disappears.

The "≥ 2 other words" cut for setting a word aside is fine as is.

---

## Also found (outside R1–R8, same code path)

- **Junk Terms in the vocabulary:** "optometrists prescribe" (an expert-tier phrase), "tim", "gam", "ey", "stat", "acr". They come from the upstream n-gram extraction (mg8-model-builder PR #63/#64) and should be filtered there.
- **Thin medical and scientific vocabulary** (open item 4):
  - "dyspnea", "furosemide", "appendectomy", "hyperkeratosis", "epidermis" and "biopsy" are absent;
  - "The epidermis and dermis showed hyperkeratosis on the biopsy." → unresolved.

- **Proposed gate wording.** Replace the R1–R5 line with: "`resolve` rules R1–R8 accepted (R7 in build.py; R5 threshold and R3 20% are proposals)".
