import { Link, Outlet } from "react-router-dom";

export function AdminLayout() {
  return (
    <div className="min-h-screen bg-slate-100">
      <header className="border-b bg-slate-900 text-white">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4">
          <div className="flex items-center gap-6">
            <span className="font-semibold">Admin Console</span>
            <Link to="/admin/documents" className="text-sm text-slate-300 hover:text-white">
              Documents & Embeddings
            </Link>
            <Link to="/admin/analytics" className="text-sm text-slate-300 hover:text-white">
              Analytics
            </Link>
            <Link to="/" className="text-sm text-slate-300 hover:text-white">
              Back to Citizen Portal
            </Link>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
