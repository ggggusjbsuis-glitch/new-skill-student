args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2) stop("Usage: Rscript run_tenx_seurat_mini_v4.R <input_dir> <output_dir>")

input_dir <- args[[1]]
output_dir <- args[[2]]
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

suppressPackageStartupMessages(library(Seurat))
tenx_dir <- file.path(input_dir, "tenx")
counts <- ReadMtx(
  mtx = file.path(tenx_dir, "matrix.mtx"),
  features = file.path(tenx_dir, "features_10x.tsv"),
  cells = file.path(tenx_dir, "barcodes.tsv"),
  feature.column = 2
)
obj <- CreateSeuratObject(counts = counts, project = "exam_tenx_mini", min.cells = 0, min.features = 0)
metadata <- read.csv(file.path(input_dir, "cell_metadata.csv"), stringsAsFactors = FALSE)
if (!all(colnames(obj) %in% metadata$barcode)) stop("Every 10x barcode must have a condition label.")
obj$condition <- metadata$condition[match(colnames(obj), metadata$barcode)]
if (any(is.na(obj$condition)) || length(unique(obj$condition)) < 2) stop("Two valid conditions are required for DEG.")

obj <- NormalizeData(obj, verbose = FALSE)
Idents(obj) <- obj$condition
deg <- FindMarkers(obj, ident.1 = "AKI", ident.2 = "Control", logfc.threshold = 0, min.pct = 0, verbose = FALSE)
deg$gene_name <- rownames(deg)
deg <- deg[, c("gene_name", setdiff(colnames(deg), "gene_name"))]
names(deg)[names(deg) == "avg_log2FC"] <- "log2FC"
names(deg)[names(deg) == "p_val"] <- "pvalue"
names(deg)[names(deg) == "p_val_adj"] <- "padj"
required <- c("gene_name", "log2FC", "pvalue", "padj")
if (!all(required %in% names(deg))) stop("DEG output does not satisfy the evaluator schema.")
deg <- deg[, c(required, setdiff(names(deg), required))]

write.csv(deg, file.path(output_dir, "deg_results.csv"), row.names = FALSE)
write.csv(data.frame(metric = c("cells", "genes", "control_cells", "aki_cells"), value = c(ncol(obj), nrow(obj), sum(obj$condition == "Control"), sum(obj$condition == "AKI"))), file.path(output_dir, "run_summary.csv"), row.names = FALSE)
saveRDS(obj, file.path(output_dir, "seurat_mini_object.rds"))
writeLines(c("method=Seurat ReadMtx + NormalizeData + FindMarkers", "scope=synthetic 10x execution fixture", "limitation=not a full QC, integration, annotation, or publication-grade workflow"), file.path(output_dir, "method_note.txt"))
