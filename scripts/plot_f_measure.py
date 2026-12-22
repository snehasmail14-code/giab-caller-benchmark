import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

callers = ["bcftools", "FreeBayes", "GATK"]
indel = [0.9535, 0.9518, 0.9816]

plt.bar(callers, indel)
plt.ylim(0.9, 1.0)
plt.title("Indel F-measure (HG002 chr20, no QUAL cutoff)")
plt.savefig("results/plots/indel_f_measure.png")

