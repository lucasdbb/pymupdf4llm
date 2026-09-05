import { Kind, RecentResponse } from "../api";
import UserCard from "./UserCard";
import { formatDate } from "../utils";

interface Props {
  kind: Kind;
  data: RecentResponse | null;
  loading: boolean;
  onRefresh: () => void;
}

const LABEL: Record<Kind, string> = {
  followers: "Seguidores recentes",
  following: "Seguidos recentes",
};

export default function RecentList({ kind, data, loading, onRefresh }: Props) {
  return (
    <section className="panel">
      <header className="panel__head">
        <div>
          <h2>{LABEL[kind]}</h2>
          {data && (
            <p className="muted">
              Snapshot de {formatDate(data.taken_at)} · {data.total_in_snapshot} perfis
              {data.from_cache && " · (cache)"}
            </p>
          )}
        </div>
        <button className="btn" onClick={onRefresh} disabled={loading}>
          {loading ? "Atualizando…" : "↻ Atualizar agora"}
        </button>
      </header>

      {!data && !loading && <p className="muted">Busque um usuário para começar.</p>}
      {loading && !data && <p className="muted">Carregando…</p>}

      {data && data.items.length === 0 && <p className="muted">Nenhum perfil encontrado.</p>}

      <div className="list">
        {data?.items.map((u) => (
          <UserCard key={u.user_id} user={u} />
        ))}
      </div>
    </section>
  );
}
