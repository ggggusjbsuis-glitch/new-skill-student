args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2) stop("Usage: Rscript run_tenx_seurat_mini.R <input_dir> <output_dir>")

input_dir <- args[[1]]
output_dir <- args[[2]]
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

suppressPackageStartupMessages(library(Seurat))
counts <- Read10X(data.dir = file.path(input_dir, "tenx"))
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

write.csv(deg, file.path(output_dir, "deseq2_compatible_deg_screen.csv"), row.names = FALSE)
write.csv(data.frame(metric = c("cells", "genes", "control_cells", "aki_cells"), value = c(ncol(obj), nrow(obj), sum(obj$condition == "Control"), sum(obj$condition == "AKI"))), file.path(output_dir, "run_summary.csv"), row.names = FALSE)
saveRDS(obj, file.path(output_dir, "seurat_mini_object.rds"))
writeLines(c("method=Seurat NormalizeData + FindMarkers", "scope=synthetic 10x execution fixture", "limitation=not a full QC, integration, annotation, or publication-grade workflow"), file.path(output_dir, "method_note.txt"))
