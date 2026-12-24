import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { App } from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("shows that the backend is connected", async () => {
  vi.stubGlobal("fetch", () => Promise.resolve(new Response('{"status":"ok"}')));
  render(<App />);
  expect(await screen.findByText("Backend connected")).toBeTruthy();
});

test("says so when the backend cannot be reached", async () => {
  vi.stubGlobal("fetch", () => Promise.reject(new TypeError("Failed to fetch")));
  render(<App />);
  expect(await screen.findByText("The backend is not running")).toBeTruthy();
});

test("treats an error response as not running", async () => {
  vi.stubGlobal("fetch", () => Promise.resolve(new Response(null, { status: 502 })));
  render(<App />);
  expect(await screen.findByText("The backend is not running")).toBeTruthy();
});
