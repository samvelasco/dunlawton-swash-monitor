invisible(try(Sys.setlocale("LC_CTYPE", "C.UTF-8"), silent = TRUE))
library(png); library(jpeg)
FONT <- "serif"
dir.create("output", showWarnings = FALSE)
save_png <- function(file, w, h, res = 300) png(file.path("output", file), width = w, height = h, units = "in", res = res, type = "cairo", family = FONT)
THRESH <- c(14, 7, 0)
STATUS <- c("Distant", "Approaching", "Near", "Inundated")
STATUS_COL <- c("#b5d1a5", "#a9b8d8", "#f2c79a", "#e9a9a0")
GREY_SHADE <- c("#F4F4F4", "#DCDCDC", "#BEBEBE", "#9C9C9C")
