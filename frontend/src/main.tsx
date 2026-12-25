import { createRoot } from "react-dom/client"
import { BrowserRouter, Routes, Route, Link } from "react-router-dom"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import App from "./App"
import "@fontsource/delius-swash-caps/latin-400.css"
import "@fontsource/jetbrains-mono/latin-400.css"
import "lxgw-wenkai-webfont/lxgwwenkai-bold.css"
import "./style.css"

const client = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
})
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />} />
        <Route path="/chat/:id" element={<App />} />
        <Route
          path="*"
          element={
            <main className="grid place-content-center h-dvh text-center gap-4">
              <img src="/guide.svg" width="280" alt="" />
              <h1>404 · 这页走丢了</h1>
              <Link className="underline" to="/">
                回到纸间向导
              </Link>
            </main>
          }
        />
      </Routes>
    </BrowserRouter>
  </QueryClientProvider>,
)
