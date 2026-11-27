source("00_settings.R")
cls <- round(readPNG("data/classmap_codes.png") * 255 / 50)
pal <- c(rgb(.35, .55, .80), rgb(.80, .92, .98), rgb(.92, .62, .45), rgb(1, .93, .65), rgb(.25, .25, .25))
ln  <- read.csv("data/swash_line.csv"); raw <- read.csv("data/raw_boundary_pixels.csv")
boxes <- list(`(a) Occlusion` = c(222, 238, 402, 350), `(b) Fragmentation` = c(650, 128, 828, 238))
save_png("Fig11_before_after.png", 7.2, 5.2)
par(mfrow = c(2, 2), mar = c(0.4, 2.6, 2, 0.4), family = FONT)
for (r in 1:2) for (b in names(boxes)) {
  bx <- boxes[[b]]; sub <- cls[(bx[2] + 1):bx[4], (bx[1] + 1):bx[3]]
  h <- nrow(sub); w <- ncol(sub)
  plot(NA, xlim = c(0, w), ylim = c(h, 0), asp = 1, axes = FALSE, xlab = "", ylab = "", xaxs = "i", yaxs = "i")
  rasterImage(as.raster(matrix(pal[sub + 1], h, w)), 0, h, w, 0, interpolate = FALSE)
  if (r == 1) {
    k <- raw$x >= bx[1] & raw$x < bx[3] & raw$y >= bx[2] & raw$y < bx[4]
    points(raw$x[k] - bx[1] + 0.5, raw$y[k] - bx[2] + 0.5, pch = 15, col = "red", cex = 0.5)
    title(b, font.main = 2, cex.main = 1.3)
    if (b == names(boxes)[1]) mtext("Before:\nraw boundary pixels", side = 2, line = 0.6, cex = 0.9)
  } else {
    k <- ln$x >= bx[1] & ln$x < bx[3]
    lines(ln$x[k] - bx[1], ln$y[k] - bx[2], col = "#e6007e", lwd = 4)
    if (b == names(boxes)[1]) mtext("After:\nswash line", side = 2, line = 0.6, cex = 0.9)
  }
  box(lwd = 1.2)
}
dev.off()
