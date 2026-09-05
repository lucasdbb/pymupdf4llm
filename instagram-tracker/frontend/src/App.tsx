import { useCallback, useEffect, useState } from "react";
import { api, ChangesResponse, Kind, Profile, RecentResponse } from "./api";
import SearchBar from "./components/SearchBar";
import RecentList from "./components/RecentList";
import ChangesView from "./components/ChangesView";
import { formatNumber } from "./utils";

type Tab = "followers" | "following" | "changes";

export default function App() {
  const [username, setUsername] = useState<string>(
    () => new URLSearchParams(location.search).get("u") ?? ""
  );
  const [tab, setTab] = useState<Tab>("followers");
  const [changesKind, setChangesKind] = useState<Kind>("followers");

  const [profile, setProfile] = useState<Profile | null>(null);
  const [recent, setRecent] = useState<Record<Kind, RecentResponse | null>>({
    followers: null,
    following: null,
  });
  const [changes, setChanges] = useState<ChangesResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [demo, setDemo] = useState(false);

  useEffect(() => {
    api.health().then((h) => setDemo(h.demo_mode)).catch(() => {});
  }, []);

  const load = useCallback(
    async (user: string, refresh = false) => {
      setLoading(true);
      setError(null);
      try {
        const [p, followers, following] = await Promise.all([
          api.profile(user),
          api.recent(user, "followers", 50, refresh),
          api.recent(user, "following", 50, refresh),
        ]);
        setProfile(p);
        setRecent({ followers, following });
        const ch = await api.changes(user, changesKind);
        setChanges(ch);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    },
    [changesKind]
  );

  function search(user: string) {
    setUsername(user);
    history.replaceState(null, "", `?u=${encodeURIComponent(user)}`);
    setProfile(null);
    setRecent({ followers: null, following: null });
    setChanges(null);
    load(user);
  }

  useEffect(() => {
    if (username) load(username);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (username && profile) {
      api.changes(username, changesKind).then(setChanges).catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [changesKind]);

  return (
    <div className="app">
      <header className="hero">
        <h1>Instagram Follower Tracker</h1>
        <p className="muted">
          Veja quem um perfil <strong>seguiu</strong> ou <strong>ganhou de seguidor</strong>{" "}
          recentemente — do mais novo para o mais antigo.
        </p>
        {demo && <div className="banner">Modo demonstração: dados fictícios</div>}
        <SearchBar initial={username} loading={loading} onSearch={search} />
        {error && <div className="error">{error}</div>}
      </header>

      {profile && (
        <section className="profile">
          <img className="profile__avatar" src={profile.profile_pic_url} alt="" referrerPolicy="no-referrer" />
          <div>
            <div className="profile__handle">
              @{profile.username} {profile.is_verified && <span className="tag tag--verified">✓</span>}
              {profile.is_private && <span className="tag">🔒 privado</span>}
            </div>
            {profile.full_name && <div className="profile__name">{profile.full_name}</div>}
            <div className="profile__counts">
              <span><strong>{formatNumber(profile.followers_count)}</strong> seguidores</span>
              <span><strong>{formatNumber(profile.following_count)}</strong> seguindo</span>
            </div>
          </div>
        </section>
      )}

      {profile && (
        <>
          <nav className="tabs">
            <button className={tab === "followers" ? "active" : ""} onClick={() => setTab("followers")}>
              Seguidores recentes
            </button>
            <button className={tab === "following" ? "active" : ""} onClick={() => setTab("following")}>
              Seguidos recentes
            </button>
            <button className={tab === "changes" ? "active" : ""} onClick={() => setTab("changes")}>
              Mudanças
            </button>
          </nav>

          {tab !== "changes" && (
            <RecentList
              kind={tab}
              data={recent[tab]}
              loading={loading}
              onRefresh={() => load(username, true)}
            />
          )}

          {tab === "changes" && (
            <>
              <div className="subtabs">
                <button className={changesKind === "followers" ? "active" : ""} onClick={() => setChangesKind("followers")}>
                  Seguidores
                </button>
                <button className={changesKind === "following" ? "active" : ""} onClick={() => setChangesKind("following")}>
                  Seguidos
                </button>
                <button className="btn" onClick={() => load(username, true)} disabled={loading}>
                  {loading ? "Atualizando…" : "↻ Novo snapshot"}
                </button>
              </div>
              <ChangesView kind={changesKind} data={changes} loading={loading} />
            </>
          )}
        </>
      )}

      <footer className="muted small">
        Uso pessoal. As listas seguem a ordem devolvida pelo Instagram (mais recente primeiro);
        a aba "Mudanças" compara os dois últimos snapshots salvos.
      </footer>
    </div>
  );
}
