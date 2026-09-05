import { ChangesResponse, Kind } from "../api";
import UserCard from "./UserCard";
import { formatDate } from "../utils";

interface Props {
  kind: Kind;
  data: ChangesResponse | null;
  loading: boolean;
}

const COPY: Record<Kind, { added: string; removed: string }> = {
  followers: { added: "Novos seguidores", removed: "Deixaram de seguir" },
  following: { added: "Começou a seguir", removed: "Deixou de seguir" },
};

export default function ChangesView({ kind, data, loading }: Props) {
  if (loading && !data) return <p className="muted">Carregando…</p>;
  if (!data) return null;

  if (!data.has_comparison) {
    return (
      <section className="panel">
        <h2>Mudanças</h2>
        <p className="muted">{data.message}</p>
      </section>
    );
  }

  const c = COPY[kind];
  return (
    <section className="panel">
      <header className="panel__head">
        <div>
          <h2>Mudanças</h2>
          <p className="muted">
            {formatDate(data.previous_snapshot!.taken_at)} → {formatDate(data.current_snapshot!.taken_at)}
          </p>
        </div>
        <div className="stats">
          <span className="stat stat--new">+{data.added.length}</span>
          <span className="stat stat--lost">−{data.removed.length}</span>
        </div>
      </header>

      <div className="columns">
        <div>
          <h3>{c.added} ({data.added.length})</h3>
          {data.added.length === 0 && <p className="muted">Nenhum.</p>}
          <div className="list">
            {data.added.map((u) => (
              <UserCard key={u.user_id} user={u} badge="novo" badgeTone="new" />
            ))}
          </div>
        </div>
        <div>
          <h3>{c.removed} ({data.removed.length})</h3>
          {data.removed.length === 0 && <p className="muted">Nenhum.</p>}
          <div className="list">
            {data.removed.map((u) => (
              <UserCard key={u.user_id} user={u} badge="saiu" badgeTone="lost" />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
