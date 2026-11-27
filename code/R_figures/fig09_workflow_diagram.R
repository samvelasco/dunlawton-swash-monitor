invisible(try(Sys.setlocale("LC_CTYPE", "C.UTF-8"), silent = TRUE))
library(ggplot2)
FONT <- "Times New Roman"
stages <- data.frame(
  title = c("Image acquisition", "Image preparation", "Segmentation and classification",
            "Swash line and swash limit", "Perspective correction",
            "Distance to driving lane", "Management status"),
  text  = c("Existing surveillance camera;\none image every 6 min",
            "Crop to the beach area;\nstandardize image size",
            "Label each pixel as sea, wet sand,\ndry sand, sky, or beach object",
            "Trace the two boundaries;\nclean up gaps and noise",
            "Convert image position\nto metres on the beach",
            "Distance from the closest point\nof each boundary to the driving lane",
            "“Distant”, “Approaching”, “Near”,\nor “Inundated”"),
  stringsAsFactors = FALSE)
evals <- data.frame(
  stage = c(3, 4, 5, 6, 7),
  title = c("1  Segmentation accuracy", "2  Boundary tracing evaluation", "3  Conversion accuracy",
            "4  Distance and status", "6  Swash vs. tide gauge"),
  text  = c("Validation accuracy, mIoU,\nand confusion matrix",
            "Images from different times of day,\nwith people and objects in view",
            "Distances from the image vs.\ntape-measured distances (RMSE)",
            "Swash distances and status\nfor example images",
            "22 and 24 June 2025, every 6 min,\nvs. NOAA Station 8721138"),
  stringsAsFactors = FALSE)
n   <- nrow(stages)
H   <- 11; GAP <- 4.5
top <- 112
stages$ytop <- top - (seq_len(n) - 1) * (H + GAP)
stages$ybot <- stages$ytop - H
stages$ymid <- stages$ytop - H / 2
MAIN <- c(27, 63); EVAL <- c(69, 100); OVR <- c(0, 21)
evals$ymid <- stages$ymid[evals$stage]
evals$ytop <- evals$ymid + H / 2
evals$ybot <- evals$ymid - H / 2
ovr_mid <- mean(range(stages$ymid))
bracket_x <- 23.5
p <- ggplot() +
  coord_cartesian(xlim = c(0, 100), ylim = c(0, 122), expand = FALSE) +
  theme_void(base_family = FONT) +
  theme(plot.background = element_rect(fill = "white", colour = NA))
p <- p +
  annotate("text", x = mean(OVR),  y = 118, label = "Overall evaluation", family = FONT, fontface = "bold", size = 4.2) +
  annotate("text", x = mean(MAIN), y = 118, label = "Monitoring workflow", family = FONT, fontface = "bold", size = 4.2) +
  annotate("text", x = mean(EVAL), y = 118, label = "How each step was evaluated", family = FONT, fontface = "bold", size = 4.2)
p <- p +
  geom_rect(data = stages, aes(xmin = MAIN[1], xmax = MAIN[2], ymin = ybot, ymax = ytop),
            fill = "white", colour = "black", linewidth = 0.7) +
  geom_text(data = stages, aes(x = mean(MAIN), y = ytop - 3.0, label = title),
            family = FONT, fontface = "bold", size = 3.7) +
  geom_text(data = stages, aes(x = mean(MAIN), y = ytop - 7.3, label = text),
            family = FONT, size = 3.0, lineheight = 0.95)
arrows <- data.frame(y1 = stages$ybot[-n], y2 = stages$ytop[-1])
p <- p + geom_segment(data = arrows, aes(x = mean(MAIN), xend = mean(MAIN), y = y1, yend = y2),
                      arrow = arrow(length = unit(2.2, "mm"), type = "closed"), linewidth = 0.7)
p <- p +
  geom_rect(data = evals, aes(xmin = EVAL[1], xmax = EVAL[2], ymin = ybot, ymax = ytop),
            fill = "white", colour = "black", linewidth = 0.6, linetype = "dashed") +
  geom_text(data = evals, aes(x = mean(EVAL), y = ytop - 3.0, label = title),
            family = FONT, fontface = "bold", size = 3.2) +
  geom_text(data = evals, aes(x = mean(EVAL), y = ytop - 7.3, label = text),
            family = FONT, size = 2.65, lineheight = 0.95) +
  geom_segment(data = evals, aes(x = EVAL[1], xend = MAIN[2] + 0.4, y = ymid, yend = ymid),
               arrow = arrow(length = unit(2.2, "mm"), type = "closed"), linewidth = 0.5, linetype = "dashed")
p <- p +
  annotate("rect", xmin = OVR[1], xmax = OVR[2], ymin = ovr_mid - H / 2, ymax = ovr_mid + H / 2,
           fill = "white", colour = "black", linewidth = 0.6, linetype = "dashed") +
  annotate("text", x = mean(OVR), y = ovr_mid + 2.5, label = "5  Processing time", family = FONT, fontface = "bold", size = 3.2) +
  annotate("text", x = mean(OVR), y = ovr_mid - 1.8, family = FONT, size = 2.65, lineheight = 0.95,
           label = "Delay per image, time\nper stage, and\ncontinuous operation") +
  annotate("segment", x = OVR[2], xend = bracket_x, y = ovr_mid, yend = ovr_mid, linetype = "dashed", linewidth = 0.6) +
  annotate("segment", x = bracket_x, xend = bracket_x, y = min(stages$ybot), yend = max(stages$ytop), linewidth = 0.7) +
  annotate("segment", x = bracket_x, xend = bracket_x + 2.5, y = max(stages$ytop), yend = max(stages$ytop), linewidth = 0.7) +
  annotate("segment", x = bracket_x, xend = bracket_x + 2.5, y = min(stages$ybot), yend = min(stages$ybot), linewidth = 0.7)
p <- p +
  annotate("rect", xmin = 2,  xmax = 8,  ymin = 1.5, ymax = 5.5, fill = "white", colour = "black", linewidth = 0.7) +
  annotate("text", x = 10, y = 3.5, label = "Workflow step", hjust = 0, family = FONT, size = 3.2) +
  annotate("rect", xmin = 38, xmax = 44, ymin = 1.5, ymax = 5.5, fill = "white", colour = "black", linewidth = 0.6, linetype = "dashed") +
  annotate("text", x = 46, y = 3.5, label = "Evaluation of a step (numbers follow the order in the text)", hjust = 0, family = FONT, size = 3.2)
dir.create("output", showWarnings = FALSE); ragg::agg_png("output/Fig09_workflow_diagram.png", width = 7.5, height = 9, units = "in", res = 300)
print(p); dev.off()
message("Saved workflow_diagram.png")
