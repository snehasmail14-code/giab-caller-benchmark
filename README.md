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

## Methods (done so far)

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

## Planned analysis

1. Compare calls with the truth set using RTG Tools `vcfeval` (restricted to the high-confidence BED and the 10 Mb region, sweeping QUAL to get full precision-recall curves).
2. Repeat with FreeBayes and GATK HaplotypeCaller.
3. Report precision, recall, F1 and runtime per caller, separately for SNPs and indels.
**4. Evaluation with RTG Tools vcfeval** (inside the GIAB high-confidence BED, restricted to the 10 Mb region, sweeping QUAL):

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

## Results: bcftools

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
- [ ] vcfeval evaluation of bcftools
- [ ] FreeBayes and GATK
- [ ] Comparison table, plots and written interpretation

## Tools
samtools, bcftools, RTG Tools 3.13 (installed with conda). Exact versions of all tools will be listed once the analysis is complete.

## Notes on compute
Everything is run on a laptop with about 3 GB of RAM, so regions are kept small and memory limits are set for RTG Tools. This also shapes how GATK will be run.

## Limitations
- One sample and one 10 Mb region, so results should not be generalised to the whole genome.
- The truth set covers high-confidence regions only. Difficult regions (repeats, segmental duplications and others) are excluded, which makes performance look better than it would genome-wide.
- Reads were subsampled to about 31x, and results can differ at other coverages.

## Repository layout
```
results/calls/   variant calls (VCF)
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

(c) 2026 Sneha Sharma. All rights reserved..
