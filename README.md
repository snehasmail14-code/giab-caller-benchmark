# Benchmarking Variant Callers on GIAB HG002 (chr20)

A small, reproducible benchmark of germline small-variant callers on a 10 Mb slice of human chromosome 20, evaluated against the Genome in a Bottle (GIAB) truth set.

## Question
How accurate are bcftools, FreeBayes and GATK HaplotypeCaller when run on the same Illumina reads and compared against the GIAB v4.2.1 truth set? How does the QUAL cutoff change precision and recall, and do SNPs and indels behave differently?

## Data

| Item | Details |
|---|---|
| Sample | HG002 (NA24385), Ashkenazi Jewish son |
| Reads | Illumina HiSeq, paired-end, PCR-free library, aligned with Novoalign to GRCh38 (GIAB file `HG002.GRCh38.60x.1.bam`, the first 20% of the 300x data) |
| Region | chr20:10,000,000-20,000,000 |
| Subsampling | 50% of reads (seed 42), giving about 31x coverage |
| Reference | GRCh38 `no_alt_plus_hs38d1` analysis set, chr20 only. This is the reference the reads were aligned to, according to the GIAB README |
| Truth set | GIAB v4.2.1 benchmark VCF and high-confidence BED (GRCh38) |

Chromosome names (`chr20`) were checked to be consistent across the BAM, reference, truth VCF and BED.

## Methods

**1. Reference.** Downloaded the GRCh38 analysis set, extracted chr20 and indexed it with samtools. The chr20 length (64,444,167) matches the BAM header.

```bash
samtools faidx <full_reference>.fna chr20 > resources/ref_chr20.fa
samtools faidx resources/ref_chr20.fa
```

**2. Reads.** The BAM was not downloaded in full (about 118 GB). `samtools view` fetched only the region of interest from the remote file using its index, and kept 50% of reads.

```bash
samtools view -b -s 42.5 "$URL" chr20:10000000-20000000 -o data/hg002.chr20_10-20Mb.bam
samtools index data/hg002.chr20_10-20Mb.bam
```

Quality check of the slice (`samtools flagstat` and `samtools depth`):

| Metric | Value |
|---|---|
| Reads | 2,104,637 |
| Mapped | 99.25% |
| Properly paired | 98.17% |
| Mean depth | 30.84x |

**3. Variant calling with bcftools** (diploid, multiallelic caller):

```bash
bcftools mpileup -Ou -f resources/ref_chr20.fa -r chr20:10000000-20000000 -a AD,DP data/hg002.chr20_10-20Mb.bam \
  | bcftools call -mv -Oz -o results/calls/bcftools.vcf.gz
bcftools index -t results/calls/bcftools.vcf.gz
```

Result: 17,113 calls before any filtering. The truth VCF has 15,829 records in the same region. These two numbers are not directly comparable: the calls are unfiltered and include sites outside the high-confidence BED.

**4. Variant calling with FreeBayes** (default settings). FreeBayes writes some nearby changes as one multi-base record (MNP or complex), so an atomized copy was also made for a fair SNP/indel split.

```bash
freebayes -f resources/ref_chr20.fa -r chr20:10000000-20000000 data/hg002.chr20_10-20Mb.bam \
  | bcftools view -Oz -o results/calls/freebayes.vcf.gz
bcftools norm -a -Oz -o results/calls/freebayes_atomized.vcf.gz results/calls/freebayes.vcf.gz
```

Result: 44,129 records (39,783 SNP, 2,385 MNP, 2,869 indel, 314 other), and 48,703 after atomizing (no MNPs or others left).

**5. Variant calling with GATK HaplotypeCaller 4.6.2.0** (separate conda env `gatk`). GATK needs a sequence dictionary and read groups. The slice had no @RG line, so one was added to a new BAM; the original BAM was not changed.

```bash
gatk CreateSequenceDictionary -R resources/ref_chr20.fa
samtools addreplacerg -r '@RG\tID:HG002\tSM:HG002\tPL:ILLUMINA\tLB:lib1' \
  -o data/hg002.chr20_10-20Mb.rg.bam data/hg002.chr20_10-20Mb.bam
samtools index data/hg002.chr20_10-20Mb.rg.bam
gatk --java-options "-Xmx1500m" HaplotypeCaller -R resources/ref_chr20.fa \
  -I data/hg002.chr20_10-20Mb.rg.bam -L chr20:10000000-20000000 -O results/calls/gatk.vcf.gz
```

Result: 16,935 records (13,970 SNP, 2,985 indel, 0 MNP). Java memory peaked at about 0.96 GB, so the whole region ran in one go on the 3 GB laptop.

**6. Evaluation with RTG Tools vcfeval** (inside the GIAB high-confidence BED, restricted to the 10 Mb region, sweeping QUAL):

```bash

RTG_MEM=1500m rtg vcfeval \
  -b resources/HG002_GRCh38_1_22_v4.2.1_benchmark.vcf.gz \
  -c results/calls/bcftools.vcf.gz \
  -t resources/ref_chr20.sdf \
  -e resources/HG002_GRCh38_1_22_v4.2.1_benchmark_noinconsistent.bed \
  --region chr20:10000000-20000000 \
  -f QUAL --threads 2 \
  -o results/eval_bcftools
```

The same command was run for every call set, changing only `-c results/calls/X.vcf.gz` and `-o results/eval_X` (X = bcftools, freebayes, freebayes_atomized, gatk). SNP and indel numbers come from the last row of `snp_roc.tsv.gz` and `non_snp_roc.tsv.gz` (all calls, no cutoff).

## Results

### All callers (inside the high-confidence BED)

| | bcftools | FreeBayes original | FreeBayes atomized | GATK |
|---|---|---|---|---|
| Precision (no cutoff) | 0.9905 | 0.9795 | 0.9749 | 0.9959 |
| Recall (no cutoff) | 0.9867 | 0.9904 | 0.9902 | 0.9910 |
| F-measure (no cutoff) | 0.9886 | 0.9849 | 0.9825 | 0.9934 |
| F-measure (best QUAL cutoff) | 0.9887 | 0.9912 | 0.9905 | 0.9936 |
| SNP F-measure | 0.9940 | 0.9907 | 0.9856 | 0.9953 |
| Indel (non-SNP) F-measure | 0.9535 | 0.9518 | 0.9627 | 0.9816 |
| False positives / false negatives | 146 / 205 | 313 / 148 | 396 / 151 | 63 / 139 |
| Runtime (real) | 1m 30.8s | 2m 3.6s | same run | 6m 52.7s (4 threads) |

- GATK had the highest F-measure overall, on SNPs and on indels, with the fewest false positives and false negatives.
- The biggest difference is on indels: GATK 0.9816, the others 0.95 to 0.96.
- FreeBayes gains most from a QUAL cutoff (0.9849 to 0.9912); bcftools and GATK barely change.
- FreeBayes SNP and indel numbers depend on how its variants are written (original vs atomized); see `FINDINGS.md`, section D.
- GATK was the slowest and used 4 threads, so runtimes are not a same-resources comparison.
- All findings, each with its status (observed, supported, untested), are in `FINDINGS.md`.

![Indel F-measure per caller](results/plots/indel_f_measure.png)

### bcftools in detail



Without a QUAL cutoff, SNPs and indels (the "non-SNP" class, which also contains a few other variant types) behave quite differently:

| | SNP | Indel (non-SNP) | Combined |
|---|---|---|---|
| Truth variants | 13,302 | 2,070 | 15,372 |
| True positives | 13,199 | 1,968 | 15,167 |
| False positives | 56 | 90 | 146 |
| False negatives | 103 | 102 | 205 |
| Precision | 0.9958 | 0.9562 | 0.9905 |
| Recall | 0.9923 | 0.9507 | 0.9867 |
| F-measure | 0.9940 | 0.9535 | 0.9886 |

- Indels are 13.5% of the truth variants but produce 62% of the false positives (90 of 146).
- Vcfeval chose a QUAL cutoff of 7.246 for the best combined F-measure (0.9887). Compared with no cutoff, it removed 15 false positives but also lost 11 true positives, so the effect was very small.
- All numbers are inside the high-confidence regions only, for one sample and one 10 Mb region.

## Status
- [x] Reference, truth set and read slice prepared and checked
- [x] bcftools calling
- [x] vcfeval evaluation of all callers
- [x] FreeBayes and GATK calling
- [x] Comparison table and written interpretation (README, FINDINGS.md)
- [x] Plot (indel F-measure)

## Tools
samtools 1.25, bcftools 1.25, FreeBayes 1.3.10 and RTG Tools 3.13 (conda env `check`); GATK 4.6.2.0 (separate conda env `gatk`).

## Notes on compute
Everything was run on a laptop with about 3 GB of RAM (WSL sees about 2.8 GB). The region was kept to 10 Mb, RTG Tools was limited with RTG_MEM=1500m and GATK with -Xmx1500m. GATK peaked at about 0.96 GB of Java memory.

## Limitations
- One sample and one 10 Mb region, so results should not be generalised to the whole genome.
- The truth set covers high-confidence regions only. Difficult regions (repeats, segmental duplications and others) are excluded, which makes performance look better than it would genome-wide.
- Reads were subsampled to about 31x, and results can differ at other coverages. Only one subsample (seed 42) was used, so variation between subsamples was not measured.
- Best-cutoff numbers are chosen using the truth set, so they are optimistic.
- Runtimes come from a single run each, and GATK used 4 threads while bcftools and FreeBayes used about one core, so they are not a same-resources comparison.
- FreeBayes SNP and indel numbers depend on how its variants are written (original vs atomized); see FINDINGS.md, section D.

## Repository layout
```
results/calls/   variant calls (VCF)
results/eval_*/  vcfeval output for each call set
results/stats/   stats, runtimes and evidence files
FINDINGS.md      detailed findings, each with its status
data/            read slice (not tracked by git)
resources/       reference and truth files (not tracked by git)
```
Large files are excluded with `.gitignore` and can be regenerated with the commands above.

## Data sources and references
- Genome in a Bottle Consortium (NIST). Reads and truth set from the GIAB FTP site.
- Zook J.M. et al. Sci Data 3, 160025 (2016). doi:10.1038/sdata.2016.25
- Wagner J. et al. Benchmarking challenging small variants with linked and long reads (GIAB v4.2.1 benchmark). doi:10.1101/2020.07.24.212712
- Krusche P. et al. Best practices for benchmarking germline small-variant calls in human genomes. Nat Biotechnol 37, 555-560 (2019). doi:10.1038/s41587-019-0054-x
- Cleary J.G. et al. Comparing variant call files for performance benchmarking of next-generation sequencing variant calling pipelines. bioRxiv (2015). doi:10.1101/023754
- Danecek P. et al. Twelve years of SAMtools and BCFtools. GigaScience 10, giab008 (2021). doi:10.1093/gigascience/giab008
- Garrison E. and Marth G. Haplotype-based variant detection from short-read sequencing. arXiv:1207.3907 (2012).
- Poplin R. et al. Scaling accurate genetic variant discovery to tens of thousands of samples. bioRxiv (2018). doi:10.1101/201178
- Schneider V.A. et al. Evaluation of GRCh38 and de novo haploid genome assemblies demonstrates the enduring quality of the reference assembly. Genome Res 27, 849-864 (2017). doi:10.1101/gr.213611.116

(c) 2026 Sneha Sharma. All rights reserved.
