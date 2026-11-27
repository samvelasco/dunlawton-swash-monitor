source("00_settings.R")
img <- readJPEG("data/rectified_zones_base.jpeg")
H <- dim(img)[1]; W <- dim(img)[2]; top <- 250; bot <- 200
save_png("Fig07_status_zones.png", 6.4, 6.4 * (H + top + bot) / W)
par(mar = c(0, 0, 0, 0), family = FONT)
plot(NA, xlim = c(0, W), ylim = c(H + bot, -top), asp = 1, axes = FALSE, xlab = "", ylab = "", xaxs = "i", yaxs = "i")
rasterImage(img, 0, H, W, 0)
zt <- 58 * 1.588; yb <- 468 * 1.588
bx <- c(`14` = 252, `7` = 350, `0` = 458) * 1.588
labs <- list(list("“Distant”", "> 14 m", 230, 1), list("“Approaching”", "7 to 14 m", 500, 2), list("“Near”", "0 to 7 m", 655, 1),
             list("“Inundated”", "swash line and swash limit\nat or past the lane edge", 1000, 1))
for (l in labs) {
  y <- if (l[[4]] == 1) -205 else -100
  text(l[[3]], y, l[[1]], font = 2, cex = 1.1); text(l[[3]], y + (if (l[[4]] == 1 && l[[1]] == "“Inundated”") 78 else 48), l[[2]], cex = 0.9, adj = c(0.5, 0.5))
  segments(l[[3]], y + 85, l[[3]], zt, lwd = 2)
}
y0 <- H + 60
segments(bx, yb, bx, y0 + 10, lwd = 2); segments(bx[1], y0 + 10, bx[3], y0 + 10, lwd = 2)
arrows(bx[2] + 5, y0 + 10, bx[3], y0 + 10, length = 0.1, lwd = 2)
text(bx[1] - 12, y0 - 22, "14 m", font = 2, cex = 1.05, adj = 1); text(bx[2] - 12, y0 - 22, "7 m", font = 2, cex = 1.05, adj = 1); text(bx[3] + 12, y0 - 22, "0 m", font = 2, cex = 1.05, adj = 0)
text(mean(bx[c(1, 3)]), y0 + 60, "Swash distance (m): measured seaward from the lane edge", cex = 0.9)
text(190, yb - 40, "Sea", font = 2, cex = 1.05, col = "white"); text(1060, yb - 70, "Driving lane", font = 2, cex = 1.05, col = "white")
dev.off()
