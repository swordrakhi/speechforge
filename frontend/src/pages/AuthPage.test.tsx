import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router";
import { describe, expect, it } from "vitest";

import { mockFetch, renderApp, USER } from "../test/utils";
import { AuthPage } from "./AuthPage";

function routes() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
      <Route path="/" element={<p>home page</p>} />
    </Routes>
  );
}

describe("AuthPage", () => {
  it("logs in, stores the token and redirects", async () => {
    const fetchMock = mockFetch({ "POST /api/auth/login": { access_token: "t1", token_type: "bearer", user: USER } });
    renderApp(routes(), { route: "/login" });
    await userEvent.type(screen.getByLabelText("Email"), "ada@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "correct horse");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("home page")).toBeInTheDocument();
    expect(localStorage.getItem("speechforge.token")).toBe("t1");
    expect(JSON.parse(String(fetchMock.mock.calls[0][1]?.body))).toEqual({
      email: "ada@example.com",
      password: "correct horse",
    });
  });

  it("shows the server's error message", async () => {
    mockFetch({
      "POST /api/auth/register": () =>
        new Response(JSON.stringify({ detail: "Email already registered" }), { status: 409 }),
    });
    renderApp(routes(), { route: "/register" });
    await userEvent.type(screen.getByLabelText("Name"), "Ada");
    await userEvent.type(screen.getByLabelText("Email"), "ada@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "password123");
    await userEvent.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Email already registered");
    expect(localStorage.getItem("speechforge.token")).toBeNull();
  });
});
