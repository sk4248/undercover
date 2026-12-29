/** What a page shows while it loads, or when the backend does not answer. */
export function Notice({ failed }: Readonly<{ failed: boolean }>) {
  return failed ? (
    <p className="notice alert" role="alert">
      Cannot reach the backend. Check that it is running with npm run dev.
    </p>
  ) : (
    <p className="notice">Loading</p>
  );
}
