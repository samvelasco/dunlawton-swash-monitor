source("00_settings.R")
img <- readPNG("data/roi_gcp_original.png")
H <- dim(img)[1]; W <- dim(img)[2]
save_png("Fig06_roi_gcp.png", 6.4, 6.4 * H / W)
par(mar = c(0, 0, 0, 0), family = FONT)
plot(NA, xlim = c(0, W), ylim = c(H, 0), asp = 1, axes = FALSE, xlab = "", ylab = "", xaxs = "i", yaxs = "i")
rasterImage(img, 0, H, W, 0)
lab <- function(x0, y0, x1, y1, txt) { rect(x0, y0, x1, y1, col = "white", border = "black"); text((x0 + x1) / 2, (y0 + y1) / 2, txt, cex = 0.6) }
lab(670, 38, 810, 70, "Region of Interest");  segments(740, 70, 790, 122, col = "#e6be00", lwd = 2)
lab(970, 38, 1130, 70, "Planar Coordinates"); segments(1050, 70, 910, 118, col = "#c80000", lwd = 2); segments(1050, 70, 1085, 122, col = "#c80000", lwd = 2)
lab(830, 535, 970, 567, "Driving Lane");      segments(910, 535, 910, 390, lwd = 2)
dev.off()
