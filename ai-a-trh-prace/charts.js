// Draws the chart cards with Charta (lib/charta). Specs and data: chart_data/, written by scripts/07_charts.R
import { configure, renderAll } from "./lib/charta/charts.js";
configure({
  lang: "en",
  root: new URL(".", import.meta.url),
  fontCss: new URL("style.css", import.meta.url),   // for the PNG export
  palette: ["#1D5FAE", "#E2662B", "#8F897E", "#257de0", "#f47230", "#00a888"],
  muted: "#B3ADA1",
  colors: { ink: "#1A1A19", ink2: "#45423D", ink3: "#5F5B54", bg: "#FFFFFF" },
});
renderAll();
