source("00_settings.R")
cn <- read.csv("data/transect_GCPs.csv")
save_png("Fig08_transects.png", 7.2, 6.6)
par(mar = c(4.2, 4.4, 2.8, 1), family = FONT)
plot(NA, xlim = c(-36, 33), ylim = c(-5, 56), asp = 1, xlab = "Cross-shore distance from the lane edge (m; landward positive)", ylab = "Along-shore distance from T1 (m)", cex.lab = 1.0)
rect(-27, -5, 0, 56, col = "#d9e6f2", border = NA); rect(0, -5, 27.4, 56, col = "#f2e7d0", border = NA); abline(v = 0, lwd = 4)
text(-24.5, 52, "Sea", font = 2, cex = 1.3, adj = 0); text(3, 52, "Driving lane / beach", font = 2, cex = 1.3, adj = 0); text(30.6, 34, "Seawall", srt = 90, font = 2)
pch <- c(sea = 21, lane = 22, wall = 24)
for (tr in c("T1", "T2", "T3")) {
  d <- cn[cn$transect == tr, ]; d <- d[order(d$cross_shore_m), ]
  lines(d$cross_shore_m, d$along_shore_m, col = "#444444", lwd = 2)
  points(d$cross_shore_m, d$along_shore_m, pch = pch[d$gcp], bg = "#d55e00", col = "black", cex = 1.8)
  text(d$cross_shore_m[1] - 1, d$along_shore_m[1] + 1.8, tr, font = 2, adj = 1, cex = 1.3)
}
y <- 22.8
arrows(-21.9, y - 5, 0, y - 5, code = 3, length = 0.08, lwd = 1.5); text(-11, y - 11.5, "lane edge\nto sea ≈ 22 m")
arrows(0, y - 5, 28.1, y - 5, code = 3, length = 0.08, lwd = 1.5); text(14, y - 11.5, "lane edge to\nseawall ≈ 28 m")
arrows(-21.9, y + 7, 28.1, y + 7, code = 3, length = 0.08, lwd = 1.5); text(-8, y + 9.8, "sea to seawall ≈ 50 m")
arrows(-30, 0, -30, 22.8, code = 3, length = 0.08, lwd = 1.5); text(-31, 11.4, "22.8 m", srt = 90, adj = c(0.5, 0))
arrows(-30, 22.8, -30, 43.5, code = 3, length = 0.08, lwd = 1.5); text(-31, 33, "20.7 m", srt = 90, adj = c(0.5, 0))
legend("top", inset = c(0, -0.09), xpd = TRUE, horiz = TRUE, bty = "n", legend = c("Sea GCP", "Lane-edge GCP", "Seawall GCP"), pch = c(21, 22, 24), pt.bg = "#d55e00", pt.cex = 1.6)
dev.off()
