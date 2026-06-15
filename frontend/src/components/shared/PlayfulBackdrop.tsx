interface PlayfulBackdropProps {
  variant?: "auth" | "app";
}

export default function PlayfulBackdrop({ variant = "app" }: PlayfulBackdropProps) {
  return (
    <div className={`playful-backdrop playful-backdrop-${variant}`} aria-hidden="true">
      <span className="buddy-blob buddy-blob-blue" />
      <span className="buddy-blob buddy-blob-orange" />
      <span className="buddy-blob buddy-blob-green" />
      <span className="buddy-spark buddy-spark-yellow" />
      <span className="buddy-spark buddy-spark-pink" />
    </div>
  );
}
