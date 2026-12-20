
"use client";

import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  Search,
  Bell,
  UserCircle,
  Menu,
  X,
} from "lucide-react";

interface HeaderProps {
  onMenuClick: () => void;
}

export default function Header({ onMenuClick }: HeaderProps) {
  const [search, setSearch] = useState("");
  const [notificationOpen, setNotificationOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const headerRef = useRef<HTMLElement>(null);

  const closeDropdowns = () => {
    setNotificationOpen(false);
    setProfileOpen(false);
  };

  useEffect(() => {
    const handleOutsideClick = (event: MouseEvent) => {
      if (
        headerRef.current &&
        !headerRef.current.contains(event.target as Node)
      ) {
        closeDropdowns();
      }
    };

    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        closeDropdowns();
      }
    };

    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleEscape);

    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleEscape);
    };
  }, []);

  const handleSearch = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!search.trim()) return;

    // Search is currently a UI placeholder.
    console.info("Search is not connected to an API yet.");
  };

  return (
    <header className="dashboard-header" ref={headerRef}>
      <div className="header-left">
        <button
          type="button"
          className="header-menu-button"
          onClick={onMenuClick}
          aria-label="Open navigation"
        >
          <Menu size={21} />
        </button>

        <div className="header-heading">
          <span className="header-eyebrow">
            AGRICULTURAL MARKET PLATFORM
          </span>

          <h1 className="header-title">
            Market Intelligence
          </h1>
        </div>
      </div>

      <div className="header-right">
        <form
          className="header-search-form"
          onSubmit={handleSearch}
        >
          <Search size={18} />

          <input
            type="search"
            placeholder="Search markets, commodities..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            aria-label="Search markets and commodities"
          />

          {search && (
            <button
              type="button"
              className="header-search-clear"
              onClick={() => setSearch("")}
              aria-label="Clear search"
            >
              <X size={15} />
            </button>
          )}
        </form>

        <div className="header-action-wrapper">
          <button
            type="button"
            className="header-icon-button"
            onClick={() => {
              setNotificationOpen((previous) => !previous);
              setProfileOpen(false);
            }}
            aria-label="Notifications"
            aria-expanded={notificationOpen}
            aria-haspopup="true"
          >
            <Bell size={20} />
          </button>

          {notificationOpen && (
            <div
              className="header-dropdown"
              role="region"
              aria-label="Notifications"
            >
              <h3>Notifications</h3>
              <p>No new notifications.</p>
            </div>
          )}
        </div>

        <div className="header-action-wrapper">
          <button
            type="button"
            className="header-profile-button"
            onClick={() => {
              setProfileOpen((previous) => !previous);
              setNotificationOpen(false);
            }}
            aria-label="Open administrator profile"
            aria-expanded={profileOpen}
            aria-haspopup="true"
          >
            <UserCircle size={29} />

            <div className="header-profile-info">
              <strong>Admin</strong>
              <span>Market Analyst</span>
            </div>
          </button>

          {profileOpen && (
            <div
              className="header-dropdown profile-dropdown"
              role="region"
              aria-label="Administrator profile"
            >
              <h3>Admin</h3>
              <p>Market Analyst</p>

              <span className="profile-status">
                Dashboard access
              </span>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
