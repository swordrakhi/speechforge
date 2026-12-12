import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { Landing } from "./Landing";
import "./landing.css";

// Hold the giant hero word until Archivo has loaded, then let it rise in.
const root = document.documentElement;
root.classList.add("fonts-pending");
const ready = () => root.classList.replace("fonts-pending", "fonts-ready");
if (document.fonts?.ready) {
  void document.fonts.ready.then(ready);
  window.setTimeout(ready, 2500);
} else {
  ready();
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Landing />
  </StrictMode>,
);
