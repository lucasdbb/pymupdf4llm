import { UserItem } from "../api";

interface Props {
  user: UserItem;
  badge?: string;
  badgeTone?: "new" | "lost" | "neutral";
}

export default function UserCard({ user, badge, badgeTone = "neutral" }: Props) {
  return (
    <a
      className="card"
      href={`https://instagram.com/${user.username}`}
      target="_blank"
      rel="noreferrer"
    >
      {user.position !== undefined && <span className="card__pos">#{user.position}</span>}
      <img
        className="card__avatar"
        src={user.profile_pic_url}
        alt=""
        loading="lazy"
        referrerPolicy="no-referrer"
      />
      <div className="card__body">
        <div className="card__handle">
          @{user.username}
          {user.is_verified && <span className="tag tag--verified" title="Verificado">✓</span>}
          {user.is_private && <span className="tag" title="Conta privada">🔒</span>}
          {user.is_mutual && <span className="tag tag--mutual" title="Segue de volta">mútuo</span>}
        </div>
        {user.full_name && <div className="card__name">{user.full_name}</div>}
      </div>
      {badge && <span className={`badge badge--${badgeTone}`}>{badge}</span>}
    </a>
  );
}
