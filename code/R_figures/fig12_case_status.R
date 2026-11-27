source("00_settings.R"); source("01_helpers.R")
save_png("Fig12_case_status.png", 7, 6.2)
layout(matrix(1:2, 2), heights = c(1, 1)); par(family = FONT)
YL <- c(-30, 42)
for (d in names(DAYS)) {
  D <- DAYS[[d]]; xl <- D$xlim
  par(mar = c(3.6, 5, 2.2, 2))
  plot(NA, xlim = xl, ylim = YL, xaxt = "n", xlab = "", ylab = "Swash distance to the\ndriving lane edge (m)", xaxs = "i", yaxs = "i", bty = "n", cex.lab = 1.15)
  edges <- c(YL[2], THRESH, YL[1])
  for (i in 1:4) rect(xl[1], edges[i + 1], xl[2], edges[i], col = STATUS_COL[i], border = NA)
  abline(h = 0, lwd = 3)
  text(xl[1] + 0.1, c(30, 10.5, 3.5, -12), paste0("“", STATUS, "”"), adj = 0, font = 2, cex = 1)
  for (s in day_segments(d)) { lines(s$h, s$y, lwd = 2.4); if (s$pts) points(s$h, s$y, pch = 16, cex = 0.7) }
  if (d == "22") {
    points(15 + 49 / 60, 15, pch = 23, bg = "white", col = "black", cex = 2.4, lwd = 2); segments(15.9, 16.5, 16.4, 23.5); text(19.4, 25, "Case 1 (workflow: > 15 m)", cex = 0.95, font = 2, adj = 1)
    points(19 + 9 / 60, -16, pch = 23, bg = "white", col = "black", cex = 2.4, lwd = 2); text(19.3, -24, "Case 2 (workflow: −16 m)", cex = 0.95, font = 2, adj = 1)
  }
  axis(1, at = seq(8, floor(xl[2]), by = 1), labels = hhmm(seq(8, floor(xl[2]), by = 1)))
  mtext("local time (EDT)", 1, 2.4, cex = 0.95)
  title(D$label, adj = 0, font.main = 2, cex.main = 1.3)
}
dev.off()
