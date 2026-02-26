/**
 * Application entry point.
 *
 * Teaching: This file does one thing — mount the React app into the DOM.
 * React.StrictMode enables extra development warnings:
 * - Detects unsafe lifecycle methods
 * - Warns about deprecated API usage
 * - Runs effects twice in dev to catch bugs (not in production)
 */

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
