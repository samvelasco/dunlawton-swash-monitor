rd <- read.csv("data/swash_readings.csv", stringsAsFactors = FALSE)
rd$h <- as.numeric(substr(rd$time_EDT, 1, 2)) + as.numeric(substr(rd$time_EDT, 4, 5)) / 60
rd$dist <- apply(rd[, c("T1_dist_m", "T2_dist_m", "T3_dist_m")], 1, function(v) if (all(is.na(v))) NA else min(v, na.rm = TRUE))
hl <- read.csv("data/tide_hilo_8721138_pred_MLLW_EDT.csv", stringsAsFactors = FALSE)
hl$t <- as.POSIXct(hl$datetime_edt, format = "%Y-%m-%d %H:%M", tz = "UTC")
tide_at <- function(day, h) {
  base <- as.POSIXct(paste0("2025-06-", day, " 00:00"), tz = "UTC")
  th <- as.numeric(difftime(hl$t, base, units = "hours")); z <- hl$height_m_mllw
  sapply(h, function(x) { j <- max(which(th <= x)); s <- (x - th[j]) / (th[j + 1] - th[j]); z[j] + (z[j + 1] - z[j]) * (1 - cos(pi * s)) / 2 })
}
ALONG <- c(T1 = 0, T2 = 22.8, T3 = 43.5); WALL <- -27.3
DAYS <- list(`22` = list(label = "6/22/2025", date = "2025-06-22", xlim = c(8, 19.5), frozen = c(9 + 33 / 60, 12 + 51 / 60)),
             `24` = list(label = "6/24/2025", date = "2025-06-24", xlim = c(8, 16),   frozen = NULL))
hhmm <- function(x) sprintf("%02d:%02d", floor(x), round((x %% 1) * 60))
day_segments <- function(d) {
  D <- DAYS[[d]]; x <- rd[rd$date == D$date, ]; out <- list()
  seg <- c(0, cumsum(diff(x$h) > 0.7))
  for (s in unique(seg)) { k <- seg == s; out[[length(out) + 1]] <- list(h = x$h[k], y = x$dist[k], pts = TRUE) }
  if (!is.null(D$frozen)) {
    i0 <- max(which(x$h < D$frozen[1])); i1 <- min(which(x$h > D$frozen[2]))
    tg <- seq(x$h[i0], x$h[i1], length.out = 60); zg <- tide_at(d, tg); w <- (zg - zg[1]) / (zg[60] - zg[1])
    out[[length(out) + 1]] <- list(h = tg, y = x$dist[i0] + w * (x$dist[i1] - x$dist[i0]), pts = FALSE)
  }
  out
}
