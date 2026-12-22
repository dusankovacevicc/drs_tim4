import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { errorMessage, mediaUrl } from "../../api/client";
import { addComment, deleteComment, listComments } from "../../api/interactions";
import { useAuth } from "../../context/useAuth";
import { formatDateTime } from "../../utils/format";
import { imageError } from "../../utils/validation";
import Avatar from "../Avatar";

const TITLE_MAX = 100;
const TEXT_MAX = 2000;
const PER_PAGE = 10;

// Komentari na stazu: lista (najnoviji prvi, "Učitaj još") i forma za novi komentar
export default function TrailComments({ trailId }) {
  const { user } = useAuth();
  const [data, setData] = useState(null); // { comments, total, hasMore }
  const [error, setError] = useState("");
  const [loadingMore, setLoadingMore] = useState(false);

  const load = useCallback(() => listComments(trailId, { perPage: PER_PAGE })
    .then(({ comments, total, hasMore }) => setData({ comments, total, hasMore }))
    .catch((err) => setError(errorMessage(err, "Komentare nije moguće učitati."))), [trailId]);

  useEffect(() => {
    load();
  }, [load]);

  function retry() {
    setError("");
    load();
  }

  // "Učitaj još" traži komentare starije od poslednjeg prikazanog (before=id), a ne "stranu 2":
  // tako brisanje ili novi komentar u međuvremenu ne preskaču i ne ponavljaju nijedan komentar
  async function loadMore() {
    setLoadingMore(true);
    try {
      const last = data.comments[data.comments.length - 1];
      const next = await listComments(trailId, { perPage: PER_PAGE, before: last.id });
      setData((d) => ({ comments: [...d.comments, ...next.comments], total: next.total, hasMore: next.hasMore }));
    } catch (err) {
      setError(errorMessage(err, "Komentare nije moguće učitati."));
    } finally {
      setLoadingMore(false);
    }
  }

  function handleAdded(comment) {
    setData((d) => ({ ...d, comments: [comment, ...d.comments], total: d.total + 1 }));
  }

  function handleDeleted(id) {
    setData((d) => ({ ...d, comments: d.comments.filter((c) => c.id !== id), total: d.total - 1 }));
  }

  return (
    <section className="card">
      <h2>Komentari{data ? ` (${data.total})` : ""}</h2>

      {/* forma tek kad je lista učitana, da novi komentar ima gde da se doda */}
      {data && (user
        ? <CommentForm trailId={trailId} onAdded={handleAdded} />
        : <p className="muted small"><Link to="/login">Prijavite se</Link> da biste ostavili komentar.</p>)}

      {error && (
        <p className="error">
          {error}{" "}
          {!data && <button type="button" className="btn-link small" onClick={retry}>Pokušaj ponovo</button>}
        </p>
      )}
      {!data && !error && <p>Učitavanje...</p>}
      {data?.total === 0 && <p className="muted">Još nema komentara. Budite prvi!</p>}

      {data?.comments.map((c) => (
        <Comment key={c.id} trailId={trailId} comment={c} onDeleted={handleDeleted} />
      ))}

      {data?.hasMore && (
        <div className="row pager">
          <button type="button" className="secondary" onClick={loadMore} disabled={loadingMore}>
            {loadingMore ? "Učitavanje..." : "Učitaj još"}
          </button>
        </div>
      )}
    </section>
  );
}

function CommentForm({ trailId, onAdded }) {
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [image, setImage] = useState(null);
  const [preview, setPreview] = useState("");
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const fileInput = useRef(null);

  // oslobodi URL pregleda kad se slika promeni ili forma nestane
  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview]);

  function pickImage(e) {
    const file = e.target.files[0];
    if (!file) return;
    const err = imageError(file);
    if (err) {
      setErrors((x) => ({ ...x, image: err }));
      e.target.value = "";
      return;
    }
    setImage(file);
    setPreview(URL.createObjectURL(file));
    setErrors((x) => ({ ...x, image: undefined }));
  }

  function clearImage() {
    setImage(null);
    setPreview("");
    if (fileInput.current) fileInput.current.value = "";
  }

  function validate() {
    const e = {};
    if (!title.trim()) e.title = "Unesite naslov.";
    else if (title.trim().length > TITLE_MAX) e.title = `Najviše ${TITLE_MAX} karaktera.`;
    if (!text.trim()) e.text = "Unesite tekst komentara.";
    else if (text.trim().length > TEXT_MAX) e.text = `Najviše ${TEXT_MAX} karaktera.`;
    return e;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const found = validate();
    setErrors(found);
    if (Object.keys(found).length) return;

    setBusy(true);
    try {
      onAdded(await addComment(trailId, { title: title.trim(), text: text.trim(), image }));
      setTitle("");
      setText("");
      clearImage();
    } catch (err) {
      setErrors(err?.response?.data?.errors || { form: errorMessage(err, "Komentar nije sačuvan.") });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="comment-form" onSubmit={handleSubmit} noValidate>
      <label className="field">
        <span>Naslov</span>
        <input value={title} maxLength={TITLE_MAX} onChange={(e) => setTitle(e.target.value)} />
        {errors.title && <span className="error">{errors.title}</span>}
      </label>
      <label className="field">
        <span>Komentar</span>
        <textarea rows={3} value={text} maxLength={TEXT_MAX} onChange={(e) => setText(e.target.value)} />
        <span className="muted small">{text.length} / {TEXT_MAX}</span>
        {errors.text && <span className="error">{errors.text}</span>}
      </label>
      <div className="row">
        <label className="button secondary">
          {image ? "Promeni sliku" : "Dodaj sliku sa staze"}
          <input ref={fileInput} type="file" accept="image/jpeg,image/png,image/gif,image/webp" hidden
                 onChange={pickImage} />
        </label>
        {preview && (
          <>
            <img className="comment-preview" src={preview} alt="" />
            <button type="button" className="btn-link small" onClick={clearImage}>Ukloni sliku</button>
          </>
        )}
        <span className="grow" />
        <button type="submit" disabled={busy}>{busy ? "Slanje..." : "Objavi komentar"}</button>
      </div>
      {errors.image && <p className="error">{errors.image}</p>}
      {errors.form && <p className="error">{errors.form}</p>}
    </form>
  );
}

function Comment({ trailId, comment, onDeleted }) {
  const { user } = useAuth();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const canDelete = user && (user.id === comment.author.id || user.role === "ADMIN");

  async function handleDelete() {
    setBusy(true);
    setError("");
    try {
      await deleteComment(trailId, comment.id);
      onDeleted(comment.id);
    } catch (err) {
      setError(errorMessage(err, "Komentar nije obrisan."));
      setBusy(false);
    }
  }

  return (
    <article className="comment">
      <div className="row tight">
        <Avatar user={comment.author} size={32} />
        <div className="grow">
          <strong>{comment.author.firstName} {comment.author.lastName}</strong>
          <div className="muted small">{formatDateTime(comment.createdAt)}</div>
        </div>
        {canDelete && !confirming && (
          <button type="button" className="btn-link small" onClick={() => setConfirming(true)}>Obriši</button>
        )}
        {canDelete && confirming && (
          <>
            <button type="button" className="danger small" onClick={handleDelete} disabled={busy}>
              {busy ? "Brisanje..." : "Da, obriši"}
            </button>
            <button type="button" className="secondary small" onClick={() => setConfirming(false)} disabled={busy}>
              Ne
            </button>
          </>
        )}
      </div>
      <h3>{comment.title}</h3>
      <p className="pre-line">{comment.text}</p>
      {comment.imageUrl && (
        <a href={mediaUrl(comment.imageUrl)} target="_blank" rel="noreferrer">
          <img className="comment-image" src={mediaUrl(comment.imageUrl)} alt={comment.title} />
        </a>
      )}
      {error && <p className="error">{error}</p>}
    </article>
  );
}
