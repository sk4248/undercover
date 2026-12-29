import { fetchInstructions } from "./api";
import { Notice } from "./Notice";
import { useApi } from "./useApi";

export function InstructionsPage() {
  const { data, failed } = useApi(fetchInstructions);
  if (!data) return <Notice failed={failed} />;

  return (
    <>
      <h1>Agent instructions</h1>
      <p className="soft">
        What the UnderCover Agent works from, along with the policy wording.
        Read only.
      </p>
      <div className="panel instructions">{data.text}</div>
    </>
  );
}
