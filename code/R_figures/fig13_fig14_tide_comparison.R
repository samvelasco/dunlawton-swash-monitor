source("00_settings.R"); source("01_helpers.R")
MARKS <- list(`22` = data.frame(h = c(8.35, 13.45, 16.45, 16.65, 17.45), l = letters[1:5], lty = c(1, 1, 2, 4, 3), lwd = c(2, 3, 2.6, 2.6, 3.2), col = c("#777777", "#000000", "#444444", "#222222", "#000000"), stringsAsFactors = FALSE),
              `24` = data.frame(h = c(8.05, 10.05, 12.05, 14.55), l = letters[1:4], lty = c(1, 2, 1, 3), lwd = c(2, 2.6, 3, 3.2), col = c("#777777", "#444444", "#000000", "#000000"), stringsAsFactors = FALSE))
nearest <- function(d, h) { x <- rd[rd$date == DAYS[[d]]$date, ]; x[which.min(abs(x$h - h)), ] }
circ <- function(x, y, l, cex = 1) { par(xpd = NA); on.exit(par(xpd = FALSE)); points(x, y, pch = 21, bg = "white", col = "black", cex = 3.2 * cex); text(x, y, l, font = 2, cex = 0.9 * cex) }
save_png("Fig13_planview.png", 7, 6.8)
layout(matrix(1:2, 1)); par(mar = c(4.2, 4.4, 2.2, 0.6), family = FONT)
for (d in names(DAYS)) {
  plot(NA, xlim = c(-5, 50), ylim = c(-30, 52), xlab = "along-shore distance from T1 (m)", ylab = if (d == "22") "distance seaward of the driving lane edge (m)" else "", axes = FALSE, xaxs = "i", yaxs = "i", cex.lab = 1.0)
  edges <- c(-30, 0, 7, 14, 52)
  for (i in 1:4) rect(-5, edges[i], 50, edges[i + 1], col = rev(GREY_SHADE)[i], border = NA)
  rect(-5, -30, 50, WALL, col = "#2b2b2b", border = NA)
  abline(h = c(7, 14), col = "#888888", lwd = 0.7); abline(h = 0, lwd = 6); abline(h = 0, col = "white", lwd = 1.6, lty = 2)
  rect(-5, 40, 50, 52, col = "white", border = NA); segments(-5, 40, 50, 40, col = "#555555", lwd = 1.5)
  segments(seq(-4, 50, by = 2), 40, seq(-4, 50, by = 2), 52, col = "#6E6E6E", lwd = 0.5)
  for (k in names(ALONG)) { segments(ALONG[k], WALL, ALONG[k], 40, col = "#9a9a9a", lwd = 0.6); { w <- strwidth(k, cex = 1) / 2 + 0.6; rect(ALONG[k] - w, 41, ALONG[k] + w, 45, col = "white", border = NA); text(ALONG[k], 43, k, cex = 0.95, font = 2) } }
  text(22, -28.7, "seawall", col = "white", cex = 0.9); text(22, 49, "SEA", font = 2, cex = 1.6)
  text(-4, 2.4, "driving lane edge", font = 2, adj = 0, cex = 0.8)
  for (i in seq_len(nrow(MARKS[[d]]))) {
    m <- MARKS[[d]][i, ]; r <- nearest(d, m$h); v <- unlist(r[c("T1_dist_m", "T2_dist_m", "T3_dist_m")]); ok <- !is.na(v)
    xs <- ALONG[ok]; vs <- v[ok]
    lines(xs, vs, col = "white", lwd = m$lwd + 3, lty = 1); lines(xs, vs, col = m$col, lwd = m$lwd + 0.4, lty = m$lty); points(xs, vs, pch = 21, bg = m$col, col = "white", cex = 1.1)
    j <- length(xs); circ(xs[j] + 3.6, vs[j], m$l, 0.8)
  }
  axis(1, at = c(0, 10, 20, 30, 40)); if (d == "22") axis(2, at = c(-20, -10, 0, 7, 14, 20, 30, 40)); box(bty = "l")
  title(DAYS[[d]]$label, adj = 0, font.main = 2, cex.main = 1.3)
}
dev.off()
save_png("Fig14_timeseries.png", 7, 8.6)
layout(matrix(1:4, 4), heights = c(3, 1.25, 3, 1.25))
for (d in names(DAYS)) for (row in 1:2) {
  D <- DAYS[[d]]; xl <- D$xlim
  if (row == 1) {
    par(mar = c(0.4, 5, 2.2, 2), family = FONT)
    plot(NA, xlim = xl, ylim = c(-20, 50), xaxt = "n", ylab = "swash distance to\nlane edge (m)", xaxs = "i", yaxs = "i", bty = "n")
    edges <- c(40, THRESH, -20)
    for (i in 1:4) rect(xl[1], edges[i + 1], xl[2], edges[i], col = GREY_SHADE[i], border = NA)
    rect(xl[1], 40, xl[2], 50, col = "white", border = NA); abline(h = seq(41, 49, by = 1.5), col = "#6E6E6E", lwd = 0.6)
    abline(h = c(7, 14), col = "#888888", lwd = 0.6); abline(h = 40, lwd = 1.5, col = "#555555"); abline(h = 0, lwd = 5); abline(h = 0, col = "white", lty = 2, lwd = 1.4)
    text(xl[2] - 0.06, 45, "SEA", adj = 1, font = 2, cex = 1.6)
    text(xl[2] - 0.06, c(27, 10.5, 3.5, -10), paste0("\u201c", STATUS, "\u201d"), adj = 1, font = 3, cex = 0.95)
    text(xl[1] + 0.08, 2.4, "driving lane edge", adj = 0, font = 2, cex = 0.95)
    for (s in day_segments(d)) { lines(s$h, s$y, lwd = 2.4); if (s$pts) points(s$h, s$y, pch = 16, cex = 0.6) }
    for (i in seq_len(nrow(MARKS[[d]]))) { m <- MARKS[[d]][i, ]; r <- nearest(d, m$h); circ(r$h, r$dist + 7, m$l, 0.8); segments(r$h, r$dist + 3.5, r$h, r$dist + 0.8) }
    title(D$label, adj = 0, font.main = 2, cex.main = 1.3)
  } else {
    par(mar = c(4, 5, 0.4, 2), family = FONT)
    th <- seq(xl[1], xl[2], length.out = 400); z <- tide_at(d, th)
    plot(th, z, type = "l", lwd = 2.2, xlim = xl, ylim = c(-0.4, 1.2), xaxt = "n", xaxs = "i", bty = "l", xlab = "local time (EDT)", ylab = "predicted tide\n(m MLLW)")
    base <- as.POSIXct(paste0("2025-06-", d, " 00:00"), tz = "UTC"); eh <- as.numeric(difftime(hl$t, base, units = "hours")); k <- eh >= xl[1] & eh <= xl[2]
    points(eh[k], hl$height_m_mllw[k], pch = 22, bg = "white", cex = 1.2); abline(h = 0, col = "#aaaaaa", lwd = 0.6)
    for (i in seq_len(nrow(MARKS[[d]]))) { m <- MARKS[[d]][i, ]; abline(v = m$h, lty = 3, col = "#666666"); text(m$h, 1.12, m$l, font = 2, cex = 0.9) }
    axis(1, at = seq(8, floor(xl[2]), by = 1), labels = hhmm(seq(8, floor(xl[2]), by = 1)))
  }
}
dev.off()
