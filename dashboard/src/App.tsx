import { ClaimPage } from "./ClaimPage";
import { QueuePage } from "./QueuePage";
import { useHash } from "./useHash";

function Page({ hash }: Readonly<{ hash: string }>) {
  const claimId = /^#\/claims\/([\w-]+)$/.exec(hash)?.[1];
  if (claimId) return <ClaimPage key={claimId} claimId={claimId} />;
  return <QueuePage />;
}

export function App() {
  const hash = useHash();
  return (
    <>
      <header className="masthead">
        <a className="brand" href="#/">
          UnderCover
        </a>
        <nav>
          <a href="#/">Queue</a>
        </nav>
      </header>
      <main>
        <Page hash={hash} />
      </main>
    </>
  );
}
