# Findings

This file records what has been observed so far, with the file that holds the evidence for each item. Every finding has a status:

- **Observed**: a number you can read directly from a file in this repository.
- **Supported**: observed, and consistent with the explanation given.
- **Partially supported**: some evidence for the explanation, but part of it is not explained.
- **Untested**: a hypothesis that has not been checked.

Scope: one sample (HG002), one 10 Mb region (chr20:10,000,000-20,000,000, GRCh38), about 31x coverage, all evaluation inside the GIAB v4.2.1 high-confidence BED. Callers run so far: bcftools and FreeBayes. GATK HaplotypeCaller has not been run yet.

Tool versions: bcftools 1.25, FreeBayes v1.3.10, RTG Tools 3.13.

---

## A. Input data checks

### A1. The read slice is of good quality
- **What was done:** `samtools view -b -s 42.5` took 50% of the reads (seed 42) from the remote BAM for chr20:10-20 Mb.
- **What was seen:** 2,104,637 reads, 99.25% mapped, 98.17% properly paired, mean depth 30.84x. A 100 kb test slice gave 32.0x before the full slice was taken.
- **Evidence:** output of `samtools flagstat` and `samtools depth` (numbers also in README).
- **Meaning:** subsampling 60x to 50% gave the expected depth of about 30x, so `-s 42.5` did what was intended.
- **Status:** Observed.
- **Caveat:** flagstat reports 0 duplicates, but the BAM was not duplicate-marked, so this does not prove there are none. The library was PCR-free according to the GIAB README, so few duplicates are expected.

### A2. Reference, reads, truth VCF and BED use the same chromosome names and a matching reference
- **What was seen:** the BAM header uses `chr20` style names, the truth VCF returns records for `chr20:10000000-20000000`, and the BED has `chr20` lines. The chr20 length is 64,444,167 in both the BAM header and `resources/ref_chr20.fa.fai`. The GIAB README says the GRCh38 BAMs were aligned to `GRCh38_no_alt_plus_hs38d1_analysis_set`, and the BAM header names `GRCh38_full_plus_hs38d1_analysis_set_minus_alts`.
- **Evidence:** BAM header (`samtools view -H`), `resources/ref_chr20.fa.fai`, GIAB README.
- **Status:** Supported.
- **Caveat:** the two reference names were treated as the same set (same chr20 length), but the sequences were not compared by checksum.

---

## B. bcftools

### B1. Raw call counts cannot be compared with the truth count
- **What was seen:** bcftools made 17,113 calls (14,103 SNPs, 3,010 indels, no MNPs, no other records). The truth VCF has 15,829 records in the 10 Mb region, and 15,372 inside the high-confidence BED (13,302 SNPs and 2,070 non-SNPs). RTG vcfeval counted 15,320 evaluated calls (true-positive calls 15,174 plus false positives 146 with no cutoff), which leaves about 1,793 calls outside the BED that were not evaluated (an estimate: 17,113 minus 15,320).
- **Evidence:** `results/stats/bcftools_stats.txt`, `results/eval_bcftools/summary.txt`.
- **Meaning:** a call count above the truth count does not by itself mean many false positives. The comparison must be made inside the BED.
- **Status:** Supported (the 1,793 figure is an estimate).

### B2. A QUAL cutoff changes the bcftools result very little
- **What was seen:**

| | TP (baseline) | FP | FN | Precision | Recall | F-measure |
|---|---|---|---|---|---|---|
| No cutoff | 15,167 | 146 | 205 | 0.9905 | 0.9867 | 0.9886 |
| QUAL >= 7.246 (best F) | 15,156 | 131 | 216 | 0.9914 | 0.9859 | 0.9887 |

  The cutoff removed 15 false positives and lost 11 true positives.
- **Evidence:** `results/eval_bcftools/summary.txt`.
- **Status:** Observed.
- **Caveat:** vcfeval picks the best cutoff using the truth set, so the "best cutoff" row is somewhat optimistic. The "no cutoff" row is not tuned.

### B3. bcftools is clearly weaker on indels than on SNPs
- **What was seen (no cutoff):**

| | Truth | TP | FP | FN | Precision | Recall | F-measure |
|---|---|---|---|---|---|---|---|
| SNP | 13,302 | 13,199 | 56 | 103 | 0.9958 | 0.9923 | 0.9940 |
| Indel (non-SNP) | 2,070 | 1,968 | 90 | 102 | 0.9562 | 0.9507 | 0.9535 |

  Indels are 13.5% of the truth variants but give 62% of the false positives (90 of 146) and half of the misses (102 of 205). About 4.4% of indel calls are false positives (90 of 2,055) compared with about 0.4% for SNPs (56 of 13,265).
- **Evidence:** last line of `results/eval_bcftools/snp_roc.tsv.gz` and `non_snp_roc.tsv.gz`. The SNP and non-SNP true positives add up to the "None" row of `summary.txt` (15,167), false positives to 146, false negatives to 205.
- **Meaning:** the combined F-measure (0.9886) hides the indel weakness.
- **Status:** Observed.
- **Caveat:** the "non-SNP" class in vcfeval contains indels and also a few other variant types.

---

## C. FreeBayes

### C1. FreeBayes makes far more records than bcftools
- **What was seen:** 44,129 records (39,783 SNPs, 2,385 MNPs, 2,869 indels, 314 other, 1,924 multiallelic sites) against 17,113 for bcftools. A record can fall into more than one type at a multiallelic site, so the types add up to more than the record count.
- **Evidence:** `results/stats/freebayes_stats.txt`, `results/stats/bcftools_stats.txt`.
- **Status:** Observed.

### C2. FreeBayes needs a QUAL cutoff much more than bcftools does
- **What was seen:**

| | QUAL cutoff | TP (baseline) | FP | FN | Precision | Recall | F-measure |
|---|---|---|---|---|---|---|---|
| No cutoff | none | 15,224 | 313 | 148 | 0.9795 | 0.9904 | 0.9849 |
| Best F | 0.073 | 15,192 | 88 | 180 | 0.9941 | 0.9883 | 0.9912 |

  A very low cutoff removed 225 false positives and lost only 32 true positives.
- **Evidence:** `results/eval_freebayes/summary.txt`.
- **Status:** Observed.
- **Caveat:** same as B2, the best cutoff is picked using the truth set.

### C3. Without filtering, the two callers make different kinds of errors
- **What was seen (no cutoff, combined):** bcftools has fewer false positives (146 vs 313) and FreeBayes has fewer false negatives (148 vs 205).
- **Evidence:** `results/eval_bcftools/summary.txt`, `results/eval_freebayes/summary.txt`.
- **Meaning:** FreeBayes is more sensitive and less specific by default.
- **Status:** Observed (one sample, one region).

### C4. At each caller's best cutoff, FreeBayes is slightly ahead overall
- **What was seen:** F-measure 0.9912 (FreeBayes, cutoff 0.073) vs 0.9887 (bcftools, cutoff 7.246).
- **Status:** Observed, but see the caveat in B2: both cutoffs are chosen with the truth set.

---

## D. Why FreeBayes SNP and indel numbers need care

### D1. FreeBayes reports multi-base records, bcftools does not
- **What was seen:** FreeBayes has 2,385 MNPs and 314 other records. bcftools has 0 of both.
- **Evidence:** `results/stats/freebayes_stats.txt`, `results/stats/bcftools_stats.txt`.
- **Status:** Observed.

### D2. For FreeBayes, true-positive call counts and baseline counts differ much more than for bcftools
- **What was seen (calls minus baseline, no cutoff):**

| | SNP | Non-SNP |
|---|---|---|
| bcftools | 13,209 - 13,199 = +10 | 1,965 - 1,968 = -3 |
| FreeBayes (original) | 12,661 - 13,226 = -565 | 2,272 - 1,998 = +274 |
| FreeBayes (atomized) | 13,282 - 13,227 = +55 | 2,110 - 1,994 = +116 |

  Overall, FreeBayes calls minus baseline was -291 (14,933 vs 15,224) before atomizing and +171 (15,392 vs 15,221) after.
- **Evidence:** `results/eval_freebayes/`, `results/eval_freebayes_atomized/`, `results/calls/freebayes_atomized.vcf.gz`.
- **Status:** Observed.

### D3. Hypothesis: merged multi-base records explain most of this gap
- **Test done:** FreeBayes calls were split with `bcftools norm -a` (atomize). Afterwards the MNP and other records were 0 (records 44,129 to 48,703: 45,320 SNPs, 3,383 indels), and vcfeval was run again with the same settings.
- **What was seen:** the SNP gap shrank from -565 to +55 and the non-SNP gap from +274 to +116, so most of the gap went away, but not all of it. True positives in the baseline barely changed (15,224 vs 15,221) and false negatives stayed similar (148 vs 151), so the same variants were found. Only the way they were counted changed.
- **Status:** Mostly supported (152 of 171 extra TP calls explained).
- **Follow-up test (D3 gap):** in eval_freebayes_atomized, tp.vcf.gz has 15,392 records at 15,240 unique positions; 150 positions carry more than one TP call. So 152 of the 171 extra TP calls (about 89%) are extra calls at a position that already has a TP call. Not checked: whether each shared position matches exactly one truth variant. The other 19 are untested (possibly nearby calls at different positions matching one truth variant). Evidence: results/stats/freebayes_atomized_d3_check.txt.
- **Not explained:** the remaining 19 extra TP calls (the original gap after atomizing was +55 SNP and +116 non-SNP; bcftools has +10 and -3).

### D4. Atomizing moves errors between the SNP and non-SNP classes
- **What was seen:**

| | SNP FP | Non-SNP FP | Total FP |
|---|---|---|---|
| FreeBayes original | 165 | 148 | 313 |
| FreeBayes atomized | 313 | 83 | 396 |

- **Evidence:** `results/eval_freebayes/` and `results/eval_freebayes_atomized/` (ROC files, last line).
- **- **Test done:** `bcftools stats` on `fp.vcf.gz` of both runs. The original false-positive list (313 records) has 209 SNPs, 64 MNPs, 75 indels and 3 other records. The atomized list (396 records) has 318 SNPs, 0 MNPs, 78 indels and 0 other records.
- **Status:** Supported. The 67 multi-base false positives (64 MNPs and 3 others) were split into SNPs, which fits non-SNP false positives falling by 65 and SNP false positives rising by 148. Not traced record by record, and the small rise in indels (75 to 78) is unexplained..
- **Meaning:** atomizing changes how errors are counted. It does not make the caller better or worse.

### D5. Which caller is better on indels depends on how variants are written
- **What was seen (no cutoff, indel/non-SNP F-measure):**

| | bcftools | FreeBayes original | FreeBayes atomized |
|---|---|---|---|
| F-measure | 0.9535 | 0.9518 | 0.9627 |

  bcftools is slightly ahead of the original FreeBayes result and FreeBayes is ahead after atomizing.
- **Evidence:** last line of `non_snp_roc.tsv.gz` in the three eval folders.
- **Status:** Observed.
- **Meaning:** this fits the GA4GH best-practice point that variant representation matters when comparing callers. The differences on indels are small (a few dozen variants), so the ranking should not be over-read.

### D6. On SNPs, bcftools is more precise and FreeBayes slightly more sensitive (atomized, no cutoff)

| | Precision | Recall | F-measure | FP | FN |
|---|---|---|---|---|---|
| bcftools SNP | 0.9958 | 0.9923 | 0.9940 | 56 | 103 |
| FreeBayes SNP (atomized) | 0.9770 | 0.9944 | 0.9856 | 313 | 75 |

- **Evidence:** `results/eval_bcftools/snp_roc.tsv.gz`, `results/eval_freebayes_atomized/snp_roc.tsv.gz`.
- **Status:** Observed.

---

## E. Runtime

### E1. FreeBayes took about 1.4 times as long as bcftools on this region
- **What was seen:** bcftools (mpileup plus call) 1 min 30.8 s real, FreeBayes (plus `bcftools view`) 2 min 3.6 s real. In both runs "user" time was close to "real" time, so each used about one core.
- **Evidence:** `results/stats/runtime.txt`.
- **Status:** Observed.
- **Caveat:** a single run each. The bcftools run wrote to `/tmp` and FreeBayes was piped through `bcftools view`, so conditions were not identical. Treat the difference as indicative only.

### E2. GATK took about 4.5 times as long as bcftools, using more CPU cores
- **What was seen:** GATK HaplotypeCaller 6 min 52.7 s real, compared with bcftools 1 min 30.8 s and FreeBayes 2 min 3.6 s. GATK's "user" time was 21 min 39.5 s, about 3 times its real time, because PairHMM used 4 threads. bcftools and FreeBayes used about one core. Peak Java memory was about 0.96 GB with -Xmx1500m.
- **Evidence:** `results/stats/runtime.txt`.
- **Status:** Observed.
- **Caveat:** a single run each, with different numbers of threads, so this is not a same-resources comparison. In CPU time (user), GATK used about 14 times as much as bcftools.

---

## F. GATK HaplotypeCaller

### F1. GATK needed extra preparation
- **What was done:** GATK 4.6.2.0 was installed in a separate conda env (gatk), so the tools in env check stayed unchanged. A sequence dictionary (ref_chr20.dict) was made with CreateSequenceDictionary. The read slice had no @RG line, so a read group (ID:HG002, SM:HG002, PL:ILLUMINA, LB:lib1) was added with samtools addreplacerg into a new file, hg002.chr20_10-20Mb.rg.bam. The original BAM used for bcftools and FreeBayes was not changed.
- **What was seen:** a 1 Mb test with -Xmx1500m used about 0.68 GB of Java memory, so the full 10 Mb region was run in one go (about 0.96 GB). GATK processed 2,104,637 reads (the same number as the slice) and filtered 17,338 for low mapping quality.
- **Status:** Observed.

### F2. GATK has the best overall result without a QUAL cutoff
- **What was seen:** 16,935 records (13,970 SNP, 2,985 indel, 0 MNP, 278 multiallelic sites). Inside the BED: TP 15,233, FP 63, FN 139, precision 0.9959, recall 0.9910, F 0.9934. This is higher than bcftools (0.9886) and FreeBayes original (0.9849) without a cutoff, and also higher than FreeBayes at its best cutoff (0.9912).
- **Evidence:** `results/stats/gatk_stats.txt`, `results/eval_gatk/summary.txt`.
- **Status:** Observed (one sample, one 10 Mb region).

### F3. A QUAL cutoff barely changes the GATK result
- **What was seen:** the best cutoff (QUAL 39.640) gives F 0.9936, compared with 0.9934 for all calls. The lowest scores in the ROC files are 30.64 (SNP) and 31.60 (indel).
- **Status:** Observed. Untested idea: GATK's default calling confidence of 30 already removes weak calls before they are written.

### F4. GATK is much better on indels
- **What was seen:** SNP: TP 13,211, FP 35, FN 91, P 0.9974, R 0.9932, F 0.9953. Indel: TP 2,022, FP 28, FN 48, P 0.9863, R 0.9768, F 0.9816. Indel F for the others: bcftools 0.9535, FreeBayes original 0.9518, FreeBayes atomized 0.9627. SNP + indel counts add up to the overall counts.
- **Evidence:** `results/stats/gatk_eval_split.txt`, `results/eval_gatk/snp_roc.tsv.gz`, `results/eval_gatk/non_snp_roc.tsv.gz`.
- **Status:** Observed. Untested idea: GATK re-assembles the local haplotypes in active regions, which is known to help with indels.

### F5. For GATK, TP-call equals TP-baseline
- **What was seen:** TP-call and TP-baseline are both 15,233 overall (SNP 13,211 / 13,211, indel 2,022 / 2,022). The gap seen for FreeBayes (D2, D3) does not appear for GATK.
- **Status:** Observed. This fits the idea in D3 that the FreeBayes gap comes from how variants are written, but it does not prove it.

---

## Summary table (inside the high-confidence BED, no QUAL cutoff)

| | bcftools | FreeBayes original | FreeBayes atomized | GATK |
|---|---|---|---|---|
| FP (combined) | 146 | 313 | 396 | 63 |
| FN (combined) | 205 | 148 | 151 | 139 |
| F-measure (combined) | 0.9886 | 0.9849 | 0.9825 | 0.9934 |
| SNP F-measure | 0.9940 | 0.9907 | 0.9856 | 0.9953 |
| Indel (non-SNP) F-measure | 0.9535 | 0.9518 | 0.9627 | 0.9816 |
| Runtime (real) | 1m 30.8s | 2m 3.6s | (same run) | 6m 52.7s (4 threads) |

The original and atomized FreeBayes columns describe the same calls counted in two ways.

---

## Not done yet
- Repeated runs for runtime.
- Investigation of the remaining 19 extra TP calls in D3.
- Results split by genomic context (repeats, difficult regions) with the GIAB stratifications.
- Other samples or regions.

## Limitations
One sample and one 10 Mb region, so the results should not be generalised to the whole genome. The GIAB high-confidence regions leave out hard parts of the genome, so real accuracy would be lower. Best-cutoff numbers are chosen with the truth set and are optimistic. Reads were subsampled to about 31x, and results may differ at other depths. Only one subsample (seed 42) was used, so variation between subsamples was not measured. Runtimes come from a single run each, and GATK used 4 threads while bcftools and FreeBayes used about one core, so the runtimes are not a same-resources comparison.

## How to check a number yourself
```bash
cat results/eval_freebayes/summary.txt
zcat results/eval_freebayes_atomized/snp_roc.tsv.gz | tail -1
zcat results/eval_freebayes_atomized/non_snp_roc.tsv.gz | tail -1
grep "^SN" results/stats/freebayes_stats.txt
cat results/stats/runtime.txt
```
The last line of each ROC file is the "no cutoff" row. The SNP and non-SNP true positives of a folder add up to the "None" row in its `summary.txt`. Column order in the ROC files: score, true positives (baseline), false positives, true positives (call), false negatives, precision, sensitivity, F-measure.
