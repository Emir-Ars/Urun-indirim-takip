import { BrowserRouter, Route, Routes } from "react-router";

import { AppShell } from "./components/layout/AppShell";
import { ComparePage } from "./pages/ComparePage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProductDetailPage } from "./pages/ProductDetailPage";
import { SellerPage } from "./pages/SellerPage";
import { SystemPage } from "./pages/SystemPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<OverviewPage />} />
        <Route path="telefon/:productKey" element={<ProductDetailPage />} />
        <Route path="karsilastir" element={<ComparePage />} />
        <Route path="satici" element={<SellerPage />} />
        <Route path="satici/:productKey" element={<SellerPage />} />
        <Route path="sistem" element={<SystemPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
