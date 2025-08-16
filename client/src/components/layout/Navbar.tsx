import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/lib/authStore";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function Navbar() {
  const { token, username, clear } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    clear();
    toast("Logged out");
    navigate("/auth");
  };

  return (
    <div className="border-b">
      <div className="mx-auto max-w-5xl px-4 h-14 flex items-center justify-between">
        <Link to="/" className="font-semibold">
          NewsApp
        </Link>
        <div className="flex items-center gap-3">
          {token ? (
            <>
              <span className="text-sm text-muted-foreground">
                Hi, {username}
              </span>
              <Button variant="outline" size="sm" onClick={handleLogout}>
                Logout
              </Button>
            </>
          ) : (
            <Button asChild size="sm">
              <Link to="/auth">Login</Link>
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
