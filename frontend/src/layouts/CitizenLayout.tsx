import { Link, Outlet, useNavigate } from "react-router-dom";
import { authApi } from "@/api/auth.api";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";
import { authStore } from "@/store/authStore";

export function CitizenLayout() {
  const { user, isAdmin } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await authApi.logout().catch(() => undefined);
    authStore.clear();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4">
          <div className="flex items-center gap-6">
            <Link to="/" className="text-lg font-bold text-primary">
              SchemeAdvisor IN
            </Link>
            <nav className="flex items-center gap-4 text-sm font-medium text-slate-600">
              <Link to="/" className="hover:text-slate-900">
                Schemes
              </Link>
              <Link to="/chat" className="hover:text-slate-900">
                AI Advisor
              </Link>
              <Link to="/eligibility" className="hover:text-slate-900">
                Eligibility
              </Link>
              <Link to="/profile" className="hover:text-slate-900">
                Profile
              </Link>
              {isAdmin && (
                <Link to="/admin/documents" className="text-primary hover:underline">
                  Admin
                </Link>
              )}
            </nav>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-sm text-muted-foreground">{user?.email}</span>
            <Button variant="outline" size="sm" onClick={handleLogout}>
              Logout
            </Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
