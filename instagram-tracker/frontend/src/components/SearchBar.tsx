import { FormEvent, useState } from "react";

interface Props {
  initial?: string;
  loading: boolean;
  onSearch: (username: string) => void;
}

export default function SearchBar({ initial = "", loading, onSearch }: Props) {
  const [value, setValue] = useState(initial);

  function submit(e: FormEvent) {
    e.preventDefault();
    const clean = value.trim().replace(/^@/, "");
    if (clean) onSearch(clean);
  }

  return (
    <form className="search" onSubmit={submit}>
      <span className="search__at">@</span>
      <input
        className="search__input"
        placeholder="nome de usuário do Instagram"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        autoFocus
        autoCapitalize="none"
        autoCorrect="off"
        spellCheck={false}
      />
      <button className="btn btn--primary" type="submit" disabled={loading || !value.trim()}>
        {loading ? "Buscando…" : "Revelar"}
      </button>
    </form>
  );
}
