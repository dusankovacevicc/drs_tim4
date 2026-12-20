import { mediaUrl } from "../api/client";

export default function Avatar({ user, size = 40 }) {
  const style = { width: size, height: size, fontSize: size * 0.4 };
  if (user?.profileImageUrl) {
    return <img className="avatar" style={style} src={mediaUrl(user.profileImageUrl)} alt="" />;
  }
  const initials = `${user?.firstName?.[0] ?? ""}${user?.lastName?.[0] ?? ""}`.toUpperCase();
  return (
    <span className="avatar avatar-initials" style={style} aria-hidden="true">
      {initials || "?"}
    </span>
  );
}
